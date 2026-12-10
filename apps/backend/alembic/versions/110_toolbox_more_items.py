"""给工具库补第二批：15 条。

首批 16 条偏「都知道的入口」，这一批补的是真正会用到、但容易漏掉的那几类：

- 查文献：PubMed（生物医学）、CORE（开放获取全文）、万方（中文学位论文）。
- 写作与工具：LanguageTool（校对）、ResearchRabbit（引文网络）、JASP（统计）、
  Pandoc（格式转换）。
- 数据：世界银行、CGSS、CHARLS、Zenodo。
- 课程：中国大学MOOC、edX、Kaggle Learn、Purdue OWL。

规矩不变：一条一个用途，`caveat` 必填——不写代价的推荐不算推荐。写入按 slug
去重，重复跑迁移不会插两份。
"""

import sqlalchemy as sa

from alembic import op

revision = "110_toolbox_more_items"
down_revision = "109_forum_toolbox_link"
branch_labels = None
depends_on = None

SEED: tuple[tuple[str, str, str, str, str, str, str, int], ...] = (
    # slug, category, name, url, summary, caveat, tags, sort_order
    (
        "pubmed",
        "finder",
        "PubMed",
        "https://pubmed.ncbi.nlm.nih.gov/",
        "生物医学文献的第一入口：摘要免费，临床试验与综述都先落这里。",
        "只管生物医学；全文大多还要去出版社，付费墙照旧。",
        "生物医学,摘要",
        7,
    ),
    (
        "core",
        "finder",
        "CORE",
        "https://core.ac.uk/",
        "开放获取论文的聚合库，按机构仓库收全文，能直接下 PDF。",
        "同一篇会有多个仓库版本，去重要自己来；中文文献很少。",
        "开放获取,全文",
        8,
    ),
    (
        "wanfang",
        "finder",
        "万方数据",
        "https://www.wanfangdata.com.cn/",
        "中文学位论文和期刊的另一条路，知网搜不到时来这儿补。",
        "全文按篇付费；广告多，检索式也不如知网细。",
        "中文,学位论文",
        9,
    ),
    (
        "languagetool",
        "tool",
        "LanguageTool",
        "https://languagetool.org/",
        "开源的语法与拼写检查，网页版和 Word 插件都能用。",
        "中文基本不管；英文也常把专业术语标成错，得逐条看。",
        "英文写作,校对",
        7,
    ),
    (
        "researchrabbit",
        "tool",
        "ResearchRabbit",
        "https://www.researchrabbitapp.com/",
        "从一篇论文长出一张引文网络，顺着作者和参考文献往下挖。",
        "要注册；库大了同步慢，导进 Zotero 前先清一遍。",
        "引文网络,文献发现",
        8,
    ),
    (
        "jasp",
        "tool",
        "JASP",
        "https://jasp-stats.org/",
        "免费的统计软件，常规检验和贝叶斯分析都是点菜单。",
        "菜单式适合教学和常规模型；复杂设计还得回 R。",
        "统计,贝叶斯",
        9,
    ),
    (
        "pandoc",
        "tool",
        "Pandoc",
        "https://pandoc.org/",
        "一份稿子转成 Word、PDF、HTML、Markdown，换投稿格式不用重排。",
        "命令行工具；复杂排版仍要 LaTeX 模板兜底。",
        "格式转换,命令行",
        10,
    ),
    (
        "worldbank",
        "data",
        "世界银行开放数据",
        "https://data.worldbank.org/",
        "全球发展指标：人口、教育、收入、能源，一个站查完。",
        "国别口径会变，跨国比较前先看指标说明和版本。",
        "宏观,跨国",
        3,
    ),
    (
        "cgss",
        "data",
        "中国综合社会调查（CGSS）",
        "http://cgss.ruc.edu.cn/",
        "中国最早的综合社会调查之一，家庭、态度、阶层都有。",
        "数据要申请；年度问卷不完全连续，跨年比较先对齐变量。",
        "社会调查,微观数据",
        4,
    ),
    (
        "charls",
        "data",
        "中国健康与养老追踪调查（CHARLS）",
        "https://charls.pku.edu.cn/",
        "中老年人健康与经济状况的全国追踪数据，做老龄化研究绕不开。",
        "申请审批要等；变量多，先读码本再动手。",
        "老龄化,追踪数据",
        5,
    ),
    (
        "zenodo",
        "data",
        "Zenodo",
        "https://zenodo.org/",
        "CERN 开的科研存档：数据、代码、预印本都能挂一个 DOI。",
        "免费额度有限（单文件 50GB）；长期可读性得自己维护。",
        "数据存档,DOI",
        6,
    ),
    (
        "icourse163",
        "course",
        "中国大学MOOC",
        "https://www.icourse163.org/",
        "国内高校的公开课，从高数到研究方法都能找到完整一门。",
        "证书收费；同名课程质量差别大，先看大纲和评价。",
        "中文课程,高校",
        3,
    ),
    (
        "edx",
        "course",
        "edX",
        "https://www.edx.org/",
        "国际名校的系统课，统计、编程、学术写作都带完整作业。",
        "免费只能旁听；证书收费，作业截止也会过期。",
        "英文课程,名校",
        4,
    ),
    (
        "kaggle-learn",
        "course",
        "Kaggle Learn",
        "https://www.kaggle.com/learn",
        "几小时一门的微课，Python、SQL、机器学习边写边跑。",
        "英文；只教工具不教统计原理，别拿它当方法论课。",
        "数据科学,微课",
        5,
    ),
    (
        "purdue-owl",
        "course",
        "Purdue OWL",
        "https://owl.purdue.edu/",
        "英文论文的格式与引用规范，APA、MLA 一条条写清楚。",
        "是英文写作规范；中文论文的格式要求它不管。",
        "学术写作,引用规范",
        6,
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
