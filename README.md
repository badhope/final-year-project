<div align="center">

<img src="docs/assets/logo-horizontal.svg" alt="Rubbish" width="300" />

# Rubbish

**Finishing the questions that are not useful enough to justify a grant.**

[Read the site](https://rubbish.argjiemi.cn/?lang=en) · [简体中文](README.zh-CN.md) · [What changed](CHANGELOG.md)

[![CI](https://github.com/badhope/rubbish/actions/workflows/ci.yml/badge.svg)](https://github.com/badhope/rubbish/actions/workflows/ci.yml)
[![License: PolyForm Noncommercial](https://img.shields.io/badge/license-PolyForm--Noncommercial--1.0.0-orange.svg)](LICENSE)

</div>

Some questions do not deserve a research proposal, but they do deserve to be written down: why the other checkout queue always moves faster; how many layers of resistance stand between you and getting out of bed; whether operant conditioning is enough if your advisor is an animal that needs to be raised.

Rubbish is a public desk for those questions. A long investigation, a failed experiment, a half-finished novel, or very serious nonsense all have a place here. Readers can push back properly, or just leave a note saying, “this can be written?”

The name is self-deprecating, not an editorial standard.

> My advisor forwarded a paper to the group and told us to take a look. Three months earlier, the student had presented the original at group meeting. The same advisor, that day, told him to skip the method and go straight to the conclusion.

— from [“How a clinical medicine graduate student survives under an old-school advisor in the age of AI”](https://rubbish.argjiemi.cn/catalog/321), translated from the Chinese original

![Rubbish home](docs/screenshots/home-2026.png)

*The home page as it is. No leaderboard, and nothing deciding the next thing you should read.*

## On the desk

- [《当“吃不死”成为最高标准：高校食堂外包制度的讨论》](https://rubbish.argjiemi.cn/catalog/322)  
  “As long as it doesn't kill anyone” as the highest standard: university cafeterias, outsourcing, and the gap between “public” and “cheap”.

- [《冬天起床为什么这么难？——一个热力学与动力学混合模型》](https://rubbish.argjiemi.cn/catalog/232)  
  Why getting out of bed in winter is hard: a mixed thermodynamic and kinetic model of blankets, warmth, hunger, and deadlines.

- [《导师为什么总转发公众号？——一次转发日志的描述性研究》](https://rubbish.argjiemi.cn/catalog/151)  
  Why advisors keep forwarding WeChat articles: 214 forwards logged over 60 days, sorted by time, source, and topic — without diagnosing the advisor.

- [《谁杀死了〈明末〉：切片舆论下的劣币驱逐良币》](https://rubbish.argjiemi.cn/catalog/335)  
  Who killed *Mingmo*: how sliced public opinion, a later reputation rebound, and an industry's incentives ended with a team dissolved.

These are not “topics”. Someone actually checked the sources, kept the notes, and left the process behind.

## Not quite a journal

It is serious here, but seriousness does not require a uniform.

- **Long pieces have versions.** A piece can change; every revision and its date stays visible. Publishing is not the end of the file.
- **Fiction is marked.** Novels, jokes, and imagined experiments are welcome, as long as readers know what they are reading.
- **No impact factor, school, or title queue.** First, does it say the thing clearly?
- **Reading needs no account.** Read first; register only when you want to write. No infinite feed engineered for time-on-site.
- **Rules are written down.** Moderation, reports, and audit records exist. The boundaries are stated, not hidden.

## What you can do

Read without signing up. If you want to write, register and submit: long work gets a stable page, short work stays in the forum. If an argument does not hold, reply under the piece or in the forum. You do not have to pick a side first.

The site also keeps a [toolbox](https://rubbish.argjiemi.cn/toolbox) of 197 entries: 89 legal free resources plus literature finders, writing tools, data sources, courses, and three official clients. Every entry states its cost or catch.

If you want to run your own: it is a FastAPI service, a React front end, an Android client in `apps/android`, and PostgreSQL. Docker Compose and Caddy are in the repo; one small server is enough. See [DEPLOY.md](DEPLOY.md).

## About

This is a personal project. No ads, no paywall, and no ambition to become a content platform. It runs on one small server; the code is hosted on GitHub, Gitee, and GitCode; Gitee is the current release line, and the GitHub mirror can lag by a release. If something breaks, I fix it.

If this place reminds you of a question you have been carrying around, go finish it. If you think the place should keep existing, a star is enough — no need to forward it or advertise it for me.

Technical notes live in [`docs/`](docs/). Source is under the [PolyForm Noncommercial License 1.0.0](LICENSE); commercial use needs a separate license.
