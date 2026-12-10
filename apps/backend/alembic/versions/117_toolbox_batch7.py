"""工具库第七批：把「从选题到存档」缺的几站补齐，共 21 条。

到 105 条。这一批不是按分类凑数，是按一条研究路线查漏：
选题（基金公告）→ 检索（DBLP、SinoMed、Cochrane、CCF 目录）→ 拿全文（Unpaywall、
文献传递）→ 实验与数据（GEO、UniProt、Dryad、Hugging Face、问卷星）→ 分析
（Posit、Quarto、VOSviewer、思源、KingDraw、Datawrapper）→ 写作规范（EQUATOR）
→ 上课（FutureLearn、OpenLearn）。

代价照旧一条条写清楚：SinoMed 要机构账号、Cochrane 全文多要订阅、文献传递按篇
收费还要等、Hugging Face 的模型许可见一个看一个。
"""

import sqlalchemy as sa

from alembic import op

revision = "117_toolbox_batch7"
down_revision = "116_toolbox_batch6"
branch_labels = None
depends_on = None

SEED: tuple[tuple[str, str, str, str, str, str, str, int], ...] = (
    # slug, category, name, url, summary, caveat, tags, sort_order
    (
        "dblp",
        "finder",
        "DBLP",
        "https://dblp.org/",
        "计算机文献的目录，会议和期刊分得清，查作者全部作品最快。",
        "只收计算机方向；作者重名要自己合并。",
        "计算机,文献目录",
        31,
    ),
    (
        "unpaywall",
        "finder",
        "Unpaywall",
        "https://unpaywall.org/",
        "给 DOI 找合法免费全文，浏览器插件一键跳。",
        "只找得到开放版本；没开放的就真没有。",
        "开放获取,全文",
        32,
    ),
    (
        "sinomed",
        "finder",
        "中国生物医学文献服务系统",
        "https://www.sinomed.ac.cn/",
        "中文医学文献的检索入口，主题词和分类号做得细。",
        "要机构账号或注册；全文多要权限。",
        "生物医学,中文",
        33,
    ),
    (
        "cochrane",
        "finder",
        "Cochrane Library",
        "https://www.cochranelibrary.com/",
        "系统综述和 Meta 分析的标杆，写循证部分先看这里。",
        "多数全文要订阅；只看摘要也能判断值不值得找。",
        "循证医学,系统综述",
        34,
    ),
    (
        "equator",
        "finder",
        "EQUATOR Network",
        "https://www.equator-network.org/",
        "CONSORT、PRISMA、STROBE 这些报告规范都在这儿。",
        "规范多，研究类型选错清单就白填。",
        "报告规范,写作",
        35,
    ),
    (
        "ccf",
        "finder",
        "中国计算机学会",
        "https://www.ccf.org.cn/Academic_Evaluation/By_category/",
        "CCF 推荐会议与期刊目录，投稿前先对分区。",
        "目录几年一版，认最新版；分区不代表录用难度。",
        "计算机,会议",
        36,
    ),
    (
        "nopss",
        "finder",
        "国家社科基金",
        "https://www.nopss.gov.cn/",
        "社科基金的指南、立项与结项公告，选题前看这两年资助什么。",
        "项目明细在基金管理系统，这里主要是公告。",
        "基金,中文",
        37,
    ),
    (
        "ucdrs",
        "finder",
        "全国图书馆参考咨询联盟",
        "http://www.ucdrs.superlib.net/",
        "馆藏查不到的中文文献，可以走文献传递拿到扫描件。",
        "要注册；按篇收费或限量，等几小时到几天。",
        "文献传递,中文",
        38,
    ),
    (
        "posit",
        "tool",
        "Posit",
        "https://posit.co/",
        "R 的 IDE 和发布工具，RStudio 换了名字还是那个用法。",
        "桌面版免费；团队服务器和发布服务收费。",
        "统计,R",
        24,
    ),
    (
        "quarto",
        "tool",
        "Quarto",
        "https://quarto.org/",
        "一份源文件出论文、幻灯片和网页，图表跟着代码更新。",
        "依赖 LaTeX 和 Pandoc，第一次配环境费劲。",
        "复现,排版",
        25,
    ),
    (
        "vosviewer",
        "tool",
        "VOSviewer",
        "https://www.vosviewer.com/",
        "文献计量的网络图，合作、共被引、关键词共现都能画。",
        "数据要从 WoS/Scopus 导；中文库支持弱。",
        "文献计量,可视化",
        26,
    ),
    (
        "siyuan",
        "tool",
        "思源笔记",
        "https://b3log.org/siyuan/",
        "国产本地优先的双链笔记，数据在自己硬盘上。",
        "多端同步要自己配；插件生态比 Obsidian 小。",
        "笔记,双链",
        27,
    ),
    (
        "kingdraw",
        "tool",
        "KingDraw",
        "http://www.kingdraw.com/",
        "免费画化学结构式，还能识别图片里的结构。",
        "复杂反应式弱于 ChemDraw；导出格式有限。",
        "化学,结构式",
        28,
    ),
    (
        "datawrapper",
        "tool",
        "Datawrapper",
        "https://www.datawrapper.de/",
        "不写代码也能出新闻级图表，地图和标注都现成。",
        "免费版导出和品牌定制有限；数据上传云端，注意保密。",
        "图表,可视化",
        29,
    ),
    (
        "geo",
        "data",
        "NCBI GEO",
        "https://www.ncbi.nlm.nih.gov/geo/",
        "基因表达与芯片数据的公共库，做生信分析的起点。",
        "元数据参差；原始数据要走 SRA，下载和整理都费劲。",
        "基因表达,生物",
        19,
    ),
    (
        "uniprot",
        "data",
        "UniProt",
        "https://www.uniprot.org/",
        "蛋白序列与功能注释的总库，查结构域和通路先来这。",
        "注释有预测成分，关键功能回实验文献核对。",
        "蛋白,生物",
        20,
    ),
    (
        "dryad",
        "data",
        "Dryad",
        "https://datadryad.org/",
        "生态与进化领域的数据仓库，很多期刊投稿时要求存这里。",
        "存储按数据量收费；公开后不能撤。",
        "数据存档,生态",
        21,
    ),
    (
        "huggingface",
        "data",
        "Hugging Face",
        "https://huggingface.co/",
        "模型、数据集和论文趋势都在这儿，复现前先看卡片。",
        "模型许可各异；商用前逐条看 license。",
        "模型,数据集",
        22,
    ),
    (
        "wjx",
        "data",
        "问卷星",
        "https://www.wjx.cn/",
        "问卷发放与回收，样本量和配额能直接设。",
        "免费版有广告和题量限制；敏感数据别放公网。",
        "问卷,调查",
        23,
    ),
    (
        "futurelearn",
        "course",
        "FutureLearn",
        "https://www.futurelearn.com/",
        "英联邦高校的短课，公共卫生、数据、研究方法都有。",
        "英文；免费只给几周访问，证书要付费。",
        "课程,英文",
        14,
    ),
    (
        "openlearn",
        "course",
        "OpenLearn",
        "https://www.open.edu/openlearn/",
        "英国开放大学的免费课程库，通识和统计入门都能补。",
        "英文；课程长度短，深内容要转去付费项目。",
        "课程,英文",
        15,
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
