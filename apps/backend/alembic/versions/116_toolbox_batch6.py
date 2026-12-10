"""工具库第六批：裁判文书、学位论文、学者身份、会议截稿、基金公告，共 10 条。

法律那一条孤了好几批，这一批给它配上判决书；学位论文、学者主页、会议 deadline
是「从读文献到投出去」之间绕不开的几站。工具只补两张画图的，数据补一个教育
追踪，课程补一个补基础的。

到 84 条：查文献 30、写作与工具 23、数据 18、课程 13。
"""

import sqlalchemy as sa

from alembic import op

revision = "116_toolbox_batch6"
down_revision = "115_toolbox_batch5"
branch_labels = None
depends_on = None

SEED: tuple[tuple[str, str, str, str, str, str, str, int], ...] = (
    # slug, category, name, url, summary, caveat, tags, sort_order
    (
        "wenshu",
        "finder",
        "中国裁判文书网",
        "https://wenshu.court.gov.cn/",
        "判决书原文，研究司法实践、写案例背景都从这儿找。",
        "要登录；公开数量比前几年收紧，部分案由查不到。",
        "判决书,法律",
        25,
    ),
    (
        "oatd",
        "finder",
        "OATD",
        "https://oatd.org/",
        "开放获取的学位论文，覆盖各国高校，摘要能直接搜。",
        "全文链接指向各校库，失效常有；中文论文少。",
        "学位论文,开放获取",
        26,
    ),
    (
        "orcid",
        "finder",
        "ORCID",
        "https://orcid.org/",
        "学者的唯一身份号，投稿、基金申请都要填，也能顺着看合作网络。",
        "资料本人维护，不完整的很多；不是评价指标。",
        "学者,身份",
        27,
    ),
    (
        "baidu-xueshu",
        "finder",
        "百度学术",
        "https://xueshu.baidu.com/",
        "中文文献的引用与被引，查一篇论文在国内谁接着做。",
        "收录不全，引用数偏低；查外文以 Crossref 为准。",
        "中文,引用",
        28,
    ),
    (
        "wikicfp",
        "finder",
        "WikiCFP",
        "http://www.wikicfp.com/cfp/",
        "各领域会议的征稿与截止日期，赶 deadline 用。",
        "用户提交，时间以官网为准；冷门会议常缺。",
        "会议,截稿",
        29,
    ),
    (
        "nsfc",
        "finder",
        "国家自然科学基金委员会",
        "https://www.nsfc.gov.cn/",
        "基金指南、项目通告与资助结果，开题找方向先看这几年在资助什么。",
        "项目详情在共享服务网，需国内网络；这里主要是公告。",
        "基金,中文",
        30,
    ),
    (
        "drawio",
        "tool",
        "draw.io",
        "https://app.diagrams.net/",
        "流程、架构、实验设计图，浏览器里画完直接存。",
        "免费版存本地或网盘，协作要自己接；模板偏工程。",
        "流程图,绘图",
        22,
    ),
    (
        "mermaid",
        "tool",
        "Mermaid",
        "https://mermaid.js.org/",
        "用几行文本画流程图，改起来比拖拽快。",
        "复杂布局控制弱；导出要另找渲染器。",
        "流程图,文本",
        23,
    ),
    (
        "ceps",
        "data",
        "中国教育追踪调查",
        "http://ceps.ruc.edu.cn/",
        "初中到高中的追踪数据，研究教育不平等常用。",
        "申请制；变量多，清洗要花时间。",
        "教育,追踪数据",
        18,
    ),
    (
        "khan",
        "course",
        "可汗学院",
        "https://www.khanacademy.org/",
        "数学、统计、经济的基础课，补概念比啃教材快。",
        "英文；大学层次的内容少，替代不了专业课。",
        "数学,英文",
        13,
    ),
)

_INSERT = """
INSERT INTO toolbox_items
    (tenant_id, slug, name, url, category, summary, caveat, tags, sort_order, is_active, created_at)
VALUES
    (:tenant_id, :slug, :name, :url, :category, :summary, :caveat, :tags, :sort_order, TRUE,
     CURRENT_TIMESTAMP)
"""


def upgrade() -> None:
    bind = op.get_bind()
    tenants = bind.execute(sa.text("SELECT id FROM tenants ORDER BY id")).all()
    for (tenant_id,) in tenants:
        for slug, category, name, url, summary, caveat, tags, sort_order in SEED:
            exists = bind.execute(
                sa.text(
                    "SELECT 1 FROM toolbox_items WHERE tenant_id = :tenant_id AND slug = :slug"
                ),
                {"tenant_id": tenant_id, "slug": slug},
            ).first()
            if exists:
                continue
            bind.execute(
                sa.text(_INSERT),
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
    bind = op.get_bind()
    slugs = [row[0] for row in SEED]
    bind.execute(
        sa.text("DELETE FROM toolbox_items WHERE slug IN :slugs").bindparams(
            sa.bindparam("slugs", expanding=True)
        ),
        {"slugs": slugs},
    )
