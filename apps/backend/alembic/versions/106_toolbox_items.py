"""Create the curated toolbox table and seed the first batch.

论坛「资源与工具」板块收读者讨论，这张表放站点自己认账的推荐：一条一个
用途，`caveat` 必填。首批 16 条覆盖查文献、写作工具、数据与课程四类，
全部是公开可访问、不需要机构订阅就能用的入口。
"""

import sqlalchemy as sa

from alembic import op

revision = "106_toolbox_items"
down_revision = "105_forum_tools_board"
branch_labels = None
depends_on = None

SEED: tuple[tuple[str, str, str, str, str, str, str, int], ...] = (
    # slug, category, name, url, summary, caveat, tags, sort_order
    (
        "semantic-scholar",
        "finder",
        "Semantic Scholar",
        "https://www.semanticscholar.org/",
        "语义检索和引用网络一起给，找「这篇还被谁接着做」比堆关键词快。",
        "中文文献覆盖一般，查国内期刊别指望它。",
        "英文文献,引用网络",
        1,
    ),
    (
        "openalex",
        "finder",
        "OpenAlex",
        "https://openalex.org/",
        "全量开放元数据，有 API，能按机构、年份、主题批量筛。",
        "要会读 JSON；网页界面很弱，适合写脚本的人。",
        "开放数据,API",
        2,
    ),
    (
        "connected-papers",
        "finder",
        "Connected Papers",
        "https://www.connectedpapers.com/",
        "给一篇论文画一张邻域图，开题前摸清谁和谁一伙。",
        "免费额度每月有限，图里的文献偏旧。",
        "开题,文献图",
        3,
    ),
    (
        "arxiv",
        "finder",
        "arXiv",
        "https://arxiv.org/",
        "预印本第一时间，物理、数学、计算机的新东西都先落这里。",
        "没过同行评审，看到一个结论先别当定论。",
        "预印本",
        4,
    ),
    (
        "ncpssd",
        "finder",
        "国家哲学社会科学文献中心",
        "https://www.ncpssd.org/",
        "中文社科全文免费，注册就能读，不挑学校。",
        "收录年限不齐，新刊常常缺。",
        "中文,社科",
        5,
    ),
    (
        "cnki",
        "finder",
        "中国知网",
        "https://www.cnki.net/",
        "中文文献最全，学位论文和引文索引都靠它。",
        "按篇付费很贵，先看学校有没有订阅。",
        "中文,学位论文",
        6,
    ),
    (
        "zotero",
        "tool",
        "Zotero",
        "https://www.zotero.org/",
        "开源文献管理，抓取、标注、引用一条线走完。",
        "官方同步空间很小，库大了要自己配 WebDAV。",
        "文献管理",
        1,
    ),
    (
        "better-bibtex",
        "tool",
        "Better BibTeX",
        "https://retorque.re/zotero-better-bibtex/",
        "给 Zotero 条目固定引用键，LaTeX 引用不会因为改名断掉。",
        "只对 LaTeX 工作流有意义，Markdown 用户可跳过。",
        "Zotero,LaTeX",
        2,
    ),
    (
        "overleaf",
        "tool",
        "Overleaf",
        "https://www.overleaf.com/",
        "在线 LaTeX，多人同时改一篇稿不打架。",
        "免费版协作人数与编译时长都有限；投稿前本地再编译一遍。",
        "LaTeX,协作",
        3,
    ),
    (
        "typst",
        "tool",
        "Typst",
        "https://typst.app/",
        "比 LaTeX 学得快，编译秒出，改一个词立刻看到结果。",
        "期刊模板少，投老牌刊物最后还是得回 LaTeX。",
        "排版",
        4,
    ),
    (
        "obsidian",
        "tool",
        "Obsidian",
        "https://obsidian.md/",
        "本地 Markdown 笔记，双链把零散想法连起来。",
        "同步要自己解决；插件装多了会变成另一个项目。",
        "笔记",
        5,
    ),
    (
        "deepl",
        "tool",
        "DeepL",
        "https://www.deepl.com/",
        "英译中可读性最好，读长句不容易断气。",
        "术语要自己校，公式和表格会乱。",
        "翻译",
        6,
    ),
    (
        "cfps",
        "data",
        "中国家庭追踪调查（CFPS）",
        "https://www.isss.pku.edu.cn/cfps/",
        "微观追踪数据，做家庭、教育、收入研究绕不开。",
        "要申请、要签协议，清洗成本高。",
        "微观数据",
        1,
    ),
    (
        "nbs",
        "data",
        "国家统计局",
        "https://data.stats.gov.cn/",
        "宏观口径的基准，写背景段必备。",
        "更新有滞后，口径变过几次，引用要注明年份。",
        "宏观数据",
        2,
    ),
    (
        "mit-ocw",
        "course",
        "MIT OpenCourseWare",
        "https://ocw.mit.edu/",
        "课程视频、讲义、习题全部公开，不用注册。",
        "全英文，且不提供证书。",
        "公开课",
        1,
    ),
    (
        "coursera",
        "course",
        "Coursera（旁听）",
        "https://www.coursera.org/",
        "大部分课可以免费旁听。",
        "作业与证书要付费；旁听看不到评分。",
        "课程",
        2,
    ),
)


def upgrade() -> None:
    op.create_table(
        "toolbox_items",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("tenant_id", sa.Uuid(), nullable=False),
        sa.Column("slug", sa.String(length=40), nullable=False),
        sa.Column("name", sa.String(length=80), nullable=False),
        sa.Column("url", sa.String(length=300), nullable=False),
        sa.Column("category", sa.String(length=16), nullable=False, server_default="tool"),
        sa.Column("summary", sa.String(length=200), nullable=False),
        sa.Column("caveat", sa.String(length=200), nullable=False),
        sa.Column("tags", sa.String(length=120), nullable=True),
        sa.Column("sort_order", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
        sa.ForeignKeyConstraint(["tenant_id"], ["tenants.id"], ondelete="CASCADE"),
        sa.UniqueConstraint("tenant_id", "slug", name="uq_toolbox_items_tenant_slug"),
    )
    op.create_index("ix_toolbox_items_tenant_id", "toolbox_items", ["tenant_id"])
    op.create_index("ix_toolbox_items_category", "toolbox_items", ["category"])

    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.execute("ALTER TABLE toolbox_items ENABLE ROW LEVEL SECURITY")
        op.execute("ALTER TABLE toolbox_items FORCE ROW LEVEL SECURITY")
        op.execute(
            """
            CREATE POLICY tenant_isolation ON toolbox_items
                USING (tenant_id::text = current_setting('app.current_tenant_id', true))
                WITH CHECK (tenant_id::text = current_setting('app.current_tenant_id', true))
            """
        )

    tenants = bind.execute(sa.text("SELECT id FROM tenants ORDER BY id")).all()
    for (tenant_id,) in tenants:
        existing = bind.execute(
            sa.text("SELECT count(*) FROM toolbox_items WHERE tenant_id = :tenant_id"),
            {"tenant_id": tenant_id},
        ).scalar_one()
        if existing:
            continue
        for slug, category, name, url, summary, caveat, tags, sort_order in SEED:
            bind.execute(
                sa.text(
                    "INSERT INTO toolbox_items "
                    "(tenant_id, slug, name, url, category, summary, caveat, tags, sort_order, "
                    "is_active, created_at) "
                    "VALUES (:tenant_id, :slug, :name, :url, :category, :summary, :caveat, :tags, "
                    ":sort_order, TRUE, CURRENT_TIMESTAMP)"
                ),
                {
                    "tenant_id": tenant_id,
                    "slug": slug,
                    "name": name,
                    "url": url,
                    "category": category,
                    "summary": summary,
                    "caveat": caveat,
                    "tags": tags,
                    "sort_order": sort_order,
                },
            )


def downgrade() -> None:
    op.drop_index("ix_toolbox_items_category", table_name="toolbox_items")
    op.drop_index("ix_toolbox_items_tenant_id", table_name="toolbox_items")
    op.drop_table("toolbox_items")
