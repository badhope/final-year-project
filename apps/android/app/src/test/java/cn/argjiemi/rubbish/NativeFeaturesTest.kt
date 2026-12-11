package cn.argjiemi.rubbish

import kotlinx.coroutines.runBlocking
import okhttp3.OkHttpClient
import okhttp3.mockwebserver.MockResponse
import okhttp3.mockwebserver.MockWebServer
import okhttp3.mockwebserver.RecordedRequest
import org.json.JSONObject
import org.junit.After
import org.junit.Assert.*
import org.junit.Before
import org.junit.Test

class NativeFeaturesTest {
    private lateinit var server: MockWebServer
    private val signed = Session(17, "reader", "fixture-access", "fixture-refresh")
    private val topic = """{"id":9,"title":"读者提问","body":"问题正文","kind":"question","author":{"username":"reader"},"moderation_status":"published"}"""
    private val reply = """{"id":41,"body":"答复","parent_excerpt":"上文","author":{"display_name":"乙"}}"""
    private val policy = """{"registration_open":true,"registration_invite_required":true,"registration_email_code_required":true,"captcha_required_for_registration":true,"email_delivery":true}"""
    private fun api(initial: Session? = null): JournalApi {
        val store = object : SessionStore {
            private var current = initial
            override fun read() = current
            override fun write(session: Session?) { current = session }
        }
        return JournalApi(store, server.url("/api/"), OkHttpClient.Builder().retryOnConnectionFailure(false).build())
    }
    private fun respond(body: String, status: Int = 200) {
        server.enqueue(MockResponse().setResponseCode(status).setBody(body))
    }
    private fun request(path: String, method: String): RecordedRequest {
        val r = server.takeRequest()
        assertEquals(path, r.requestUrl!!.encodedPath)
        assertEquals(method, r.method)
        return r
    }
    private fun RecordedRequest.json() = JSONObject(body.readUtf8())

    @Before fun start() { server = MockWebServer(); server.start() }
    @After fun stop() { server.shutdown() }

    @Test fun registrationUsesTheVersionReadAndTheCurrentChallengePolicy() = runBlocking {
        val api = api()
        respond(policy)
        respond("""{"version":"agreement-5","markdown":"# 协议\n阅读文本"}""")
        respond("{}", 202)
        respond("{}", 201)
        val rules = api.registrationPolicy()
        val agreement = api.agreement()
        assertTrue(rules.emailCode && rules.invite && rules.open && rules.emailDelivery)
        assertFalse(rules.captcha)
        assertEquals("# 协议\n阅读文本", agreement.markdown)
        api.sendRegistrationCode(" fixture@example.invalid ")
        api.register(" fixture@example.invalid ", " 读者甲 ", "example-password", agreement.version,
            "123456", "ABCD", null, "")
        request("/api/capabilities", "GET")
        request("/api/privacy/registration-agreement", "GET")
        assertEquals("fixture@example.invalid", request("/api/auth/register/email-code/request", "POST").json().getString("email"))
        val registration = request("/api/auth/register", "POST")
        assertNull(registration.getHeader("Authorization"))
        val body = registration.json()
        assertEquals("agreement-5", body.getString("accepted_agreement_version"))
        assertEquals("读者甲", body.getString("username"))
        assertEquals("123456", body.getString("email_code"))
        assertEquals("ABCD", body.getString("invite_code"))
        assertFalse(body.has("captcha_token"))
        assertNull(api.account.value)
    }

    @Test fun manualChallengeAndStaleAgreementDoNotReplayRegistration() = runBlocking {
        val api = api()
        respond(JSONObject(policy).put("registration_email_code_required", false).toString())
        respond("""{"question":"验证题","token":"fixture-challenge"}""")
        respond("""{"detail":"协议已更新"}""", 428)
        assertTrue(api.registrationPolicy().captcha)
        val captcha = api.captcha()
        val err = runCatching { api.register("a@example.invalid", "reader", "example-password", "stale",
            null, null, captcha, " sample ") }.exceptionOrNull() as ServiceError
        assertEquals(428, err.status)
        request("/api/capabilities", "GET")
        request("/api/auth/captcha", "GET")
        val data = request("/api/auth/register", "POST").json()
        assertEquals("fixture-challenge", data.getString("captcha_token"))
        assertEquals("sample", data.getString("captcha_answer"))
        assertFalse(data.has("email_code"))
        assertEquals(3, server.requestCount)
    }

    @Test fun resetLinkAndRequestUseOnlyTheOfficialFlow() = runBlocking {
        val api = api()
        val link = "$SITE/reset-password?token=sample-token"
        assertEquals("sample-token", resetToken(" $link "))
        assertNull(resetToken("$link&token=second"))
        assertNull(resetToken("https://journal.example/reset-password?token=t"))
        assertNull(resetToken(link.replace("https:", "http:")))
        assertNull(resetToken(link.replace("/reset-password", "/catalog/8")))
        respond("{}", 202)
        respond("{}")
        api.requestPasswordReset(" fixture@example.invalid ")
        api.resetPassword(requireNotNull(resetToken(link)), "example-new-password")
        assertEquals("fixture@example.invalid", request("/api/auth/forgot-password", "POST").json().getString("email"))
        val payload = request("/api/auth/reset-password", "POST").json()
        assertEquals("sample-token", payload.getString("token"))
        assertEquals("example-new-password", payload.getString("new_password"))
    }

    @Test fun searchAndReplyPaginationUseServerMetadata() = runBlocking {
        val api = api()
        respond("""{"data":[$topic],"meta":{"page":2,"total":34,"total_pages":3}}""")
        server.enqueue(MockResponse().setBody("[$reply]").setHeader("X-Has-More", "1")
            .setHeader("X-Next-Before-Id", "87"))
        respond("[]")
        val result = api.topics(" A&B / 读 ", "unanswered", 2)
        assertTrue(result.items.single().question)
        assertEquals(34, result.total)
        val q = request("/api/forum/topics", "GET").requestUrl!!
        assertEquals("A&B / 读", q.queryParameter("q"))
        assertEquals("unanswered", q.queryParameter("sort"))
        assertEquals("2", q.queryParameter("page"))
        val first = api.replies(9)
        assertEquals(87L, first.next)
        assertEquals("乙", first.items.single().author)
        assertEquals("上文", first.items.single().parentExcerpt)
        assertNull(api.replies(9, first.next).next)
        assertNull(request("/api/forum/topics/9/replies", "GET").requestUrl!!.queryParameter("before_id"))
        assertEquals("87", request("/api/forum/topics/9/replies", "GET").requestUrl!!.queryParameter("before_id"))
    }

    @Test fun signedReplyPreservesAuthorAndParentAndIsSentOnce() = runBlocking {
        val api = api(signed)
        respond("""{"id":17}""")
        respond(reply, 201)
        assertEquals(41L, api.publishReply(9, " 答复 ", signed.uid, 12).id)
        request("/api/auth/me", "GET")
        val r = request("/api/forum/topics/9/replies", "POST")
        assertEquals("Bearer fixture-access", r.getHeader("Authorization"))
        val body = r.json()
        assertEquals("答复", body.getString("body"))
        assertEquals(12L, body.getLong("parent_id"))
        assertEquals(2, server.requestCount)
    }

    @Test fun anonymousTopicSendsOnceAndARejectedWriteIsNotReplayed() = runBlocking {
        val api = api()
        respond(topic, 201)
        assertEquals(9L, api.publishTopic(" 读者提问 ", " 问题正文 ", true, null).id)
        val r = request("/api/forum/topics", "POST")
        assertNull(r.getHeader("Authorization"))
        assertEquals("question", r.json().getString("kind"))
        respond("{}", 503)
        assertEquals(503, (runCatching { api.publishReply(9, "文字", null) }.exceptionOrNull() as ServiceError).status)
        assertEquals(2, server.requestCount)
    }

    @Test fun signedPublicationStopsIfTheAccountChangesOrExpires() = runBlocking {
        val api = api(signed)
        assertEquals(401, (runCatching { api.publishReply(9, "文字", null) }.exceptionOrNull() as ServiceError).status)
        assertEquals(0, server.requestCount)
        respond("""{"id":18}""")
        assertEquals(401, (runCatching { api.publishReply(9, "文字", signed.uid) }.exceptionOrNull() as ServiceError).status)
        request("/api/auth/me", "GET")
        respond("{}", 401)
        respond("{}", 401)
        assertEquals(401, (runCatching { api.publishReply(9, "文字", signed.uid) }.exceptionOrNull() as ServiceError).status)
        request("/api/auth/me", "GET")
        request("/api/auth/refresh", "POST")
        assertEquals(3, server.requestCount)
        assertNull(api.account.value)
    }

    @Test fun personalWorkbenchUsesProtectedRowsAndReviewRoles() = runBlocking {
        val api = api(signed)
        val row = """{"id":33,"title":"示例稿件","abstract":"作者摘要","status":"under_review","updated_at":"2026-01-09T00:00:00"}"""
        respond("""{"data":[$row],"meta":{"page":1,"total":1,"total_pages":1}}""")
        respond(row)
        respond("""{"roles":["author"]}""")
        respond("""{"roles":["reviewer"]}""")
        respond("""{"pending":{"items":[{"assignment_id":3,"title":"待审示例","status":"pending","due_label":"还剩 2 天"}]},"completed":{"items":[]}}""")
        assertEquals("2026-01-09", api.mySubmissions(1).items.single().updated)
        assertEquals("作者摘要", api.submission(33).abstract)
        assertFalse(api.canReview())
        assertTrue(api.canReview())
        val desk = api.reviewDesk()
        assertEquals("还剩 2 天", desk.pending.single().due)
        assertTrue(desk.completed.isEmpty())
        listOf("submissions/me", "submissions/33", "auth/me", "auth/me", "review/workbench").forEach {
            assertEquals("Bearer fixture-access", request("/api/$it", "GET").getHeader("Authorization"))
        }
    }

    @Test fun passageVisibilityAndAnchoredLinksFollowTheWebsite() {
        val restricted = JSONObject(topic).put("has_passage", true).put("paper_id", 7)
        assertTrue(Topic.from(restricted).quote.isEmpty())
        assertEquals("示例引文", Topic.from(restricted.put("passage", JSONObject().put("quote", "示例引文"))).quote)
        assertEquals("topic/9", nativeLink("$SITE/forum/9"))
        assertEquals("paper/7", nativeLink("$SITE/catalog/7"))
        assertNull(nativeLink("$SITE/catalog/7?p=1"))
        assertEquals("topic/9/41",nativeLink("$SITE/forum/9#reply-41"))
        assertNull(nativeLink("https://reader.example/forum/9"))
    }
}
