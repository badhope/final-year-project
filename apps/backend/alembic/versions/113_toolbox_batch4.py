"""工具库第四批：标准全文、中文预印本、开放获取期刊、法律文本，共 14 条。

上一批把专利与标准开了个头，但「标准只有题录」这件事一直卡着：真要看条文，
还得去国家标准全文公开系统。这一批先把标准的另一半补齐，再往生命科学实验、
质性研究、跨国数据各伸一条腿。

分类仍是四格，新条目按用途归位；`caveat` 继续写实——团体标准质量参差、
预印本没过评审、PubChem 的数据是汇总来的，这些都写在明面上。
"""

import sqlalchemy as sa

from alembic import op

revision = "113_toolbox_batch4"
down_revision = "112_geodata_tags"
branch_labels = None
depends_on = None

SEED: tuple[tuple[str, str, str, str, str, str, str, int], ...] = (
    # slug, category, name, url, summary, caveat, tags, sort_order
    (
        "openstd",
        "finder",
        "国家标准全文公开系统",
        "https://openstd.samr.gov.cn/bzgk/std/index",
        "强制性国标全文免费读、能下载；推荐性国标里非采标的也给全文。",
        "食品安全、环保、工程建设的国标不在这个系统；采标只给题录。",
        "标准,全文",
        14,
    ),
    (
        "ttbz",
        "finder",
        "全国团体标准信息平台",
        "https://www.ttbz.org.cn/",
        "学会、协会发的团体标准都在这儿，行业里跑得比国标快。",
        "团体标准质量参差，引用前看清发布主体和适用范围。",
        "标准,团体标准",
        15,
    ),
    (
        "chinaxiv",
        "finder",
        "ChinaXiv",
        "https://chinaxiv.org/",
        "中科院的中文预印本，抢首发、看国内同行还没正式发表的东西。",
        "没过同行评审，版本会改；学科偏自然科学。",
        "预印本,中文",
        16,
    ),
    (
        "doaj",
        "finder",
        "DOAJ",
        "https://doaj.org/",
        "开放获取期刊的白名单，投稿前先查这本刊在不在里面。",
        "收录只说明开放获取合规，不代表质量；不少刊仍收版面费。",
        "期刊,开放获取",
        17,
    ),
    (
        "flk-npc",
        "finder",
        "国家法律法规数据库",
        "https://flk.npc.gov.cn/",
        "法律、行政法规、地方性法规的官方文本，写政策背景从这里引。",
        "只到规范性文件，司法解释和案例要去法院系统另找。",
        "法律,政策",
        18,
    ),
    (
        "gpower",
        "tool",
        "G*Power",
        "https://gpower.hhu.de/",
        "算样本量和效应量，开题、伦理审查常要这一页数字。",
        "界面老；参数选错会算出漂亮但没用的样本量。",
        "统计,样本量",
        15,
    ),
    (
        "jamovi",
        "tool",
        "jamovi",
        "https://www.jamovi.org/",
        "菜单像 SPSS、底下跑 R，免费的统计软件。",
        "插件质量参差；复杂模型还得自己写 R。",
        "统计,免费",
        16,
    ),
    (
        "inkscape",
        "tool",
        "Inkscape",
        "https://inkscape.org/",
        "流程、机制、期刊插图的矢量图，免费画、可编辑。",
        "上手慢，大图会卡；印刷用的 CMYK 不是它的强项。",
        "绘图,矢量图",
        17,
    ),
    (
        "taguette",
        "tool",
        "Taguette",
        "https://www.taguette.org/",
        "访谈稿的编码工具，免费开源，编完能导出编码表。",
        "只做编码不做分析；多人协作很弱。",
        "质性研究,编码",
        18,
    ),
    (
        "pubchem",
        "data",
        "PubChem",
        "https://pubchem.ncbi.nlm.nih.gov/",
        "化合物结构、性质、毒理和生物活性，做实验前先查一遍。",
        "数据从各库汇总，质量不一；关键性质回原始文献核对。",
        "化合物,化学",
        11,
    ),
    (
        "rcsb-pdb",
        "data",
        "RCSB PDB",
        "https://www.rcsb.org/",
        "蛋白和核酸的三维结构，下 PDB/mmCIF 直接进 PyMOL。",
        "结构是实验条件下的快照，无序区常常缺失。",
        "结构生物,蛋白",
        12,
    ),
    (
        "un-data",
        "data",
        "联合国数据",
        "https://data.un.org/",
        "跨国人口、经济、社会指标，做国际比较的底稿。",
        "更新滞后，口径按各机构，引用要写清版本。",
        "跨国,宏观",
        13,
    ),
    (
        "open163",
        "course",
        "网易公开课",
        "https://open.163.com/",
        "国外公开课的中文字幕版，通识和入门课最方便。",
        "翻译质量参差；版权原因常下架，收藏了也可能没了。",
        "公开课,中文",
        9,
    ),
    (
        "statquest",
        "course",
        "StatQuest",
        "https://statquest.org/",
        "统计和机器学习的概念讲解，一个概念一集，配图清楚。",
        "英文；讲原理不教软件操作，得自己动手。",
        "统计,英文",
        10,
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
