"""工具库第五批：行业与地方标准、科技报告、古籍、临床注册、复现工具，共 15 条。

第四批把标准的三段接了两段（题录、国标全文），剩下行业标准与地方标准；
法律那一条孤着，是因为还没到补案例的时候。这一批顺手把人文（古籍）和
生命科学（临床注册、质粒）的缺口也补上，再加三样「结果能复现」的工具。

到 74 条，四个格子第一次都过了两位数。
"""

import sqlalchemy as sa

from alembic import op

revision = "115_toolbox_batch5"
down_revision = "114_life_science_tags"
branch_labels = None
depends_on = None

SEED: tuple[tuple[str, str, str, str, str, str, str, int], ...] = (
    # slug, category, name, url, summary, caveat, tags, sort_order
    (
        "hbba",
        "finder",
        "行业标准信息服务平台",
        "https://hbba.sacinfo.org.cn/",
        "分行列行业的行业标准入口，电力、通信、医药各归各口。",
        "多数只给题录；部分行业的全文要回主管部门查。",
        "标准,行业标准",
        19,
    ),
    (
        "dbba",
        "finder",
        "地方标准信息服务平台",
        "https://dbba.sacinfo.org.cn/",
        "各省地方标准在这里全文公开，区域研究绕不开。",
        "各地公开程度不一，个别省只给题录。",
        "标准,地方标准",
        20,
    ),
    (
        "nstrs",
        "finder",
        "国家科技报告服务系统",
        "https://www.nstrs.cn/",
        "科技项目的结题报告，方法、数据和失败经验都写在里面。",
        "要注册；不少报告只公开摘要，全文得申请。",
        "科技报告,中文",
        21,
    ),
    (
        "biorxiv",
        "finder",
        "bioRxiv",
        "https://www.biorxiv.org/",
        "生命科学预印本，比期刊早几个月看到同行的最新结果。",
        "没过同行评审，结论可能会改；引用前看清版本。",
        "预印本,生物",
        22,
    ),
    (
        "ctext",
        "finder",
        "中国哲学书电子化计划",
        "https://ctext.org/zh",
        "先秦到清代的古籍原文，在线全文检索。",
        "版本与校勘要另核；繁简转换偶尔出错。",
        "古籍,中文",
        23,
    ),
    (
        "shuge",
        "finder",
        "书格",
        "https://shuge.org/",
        "开放的古籍扫描件，高清图能直接下载。",
        "扫描版没有校勘；下载慢，部分链接会失效。",
        "古籍,扫描",
        24,
    ),
    (
        "python",
        "tool",
        "Python",
        "https://www.python.org/",
        "数据处理、爬取、画图的通用语言，脚本能反复跑。",
        "环境依赖烦，版本要锁；别拿系统自带解释器乱装包。",
        "编程,数据",
        19,
    ),
    (
        "jupyter",
        "tool",
        "Jupyter",
        "https://jupyter.org/",
        "代码、图表、说明放一页，分析过程能复现。",
        "不适合大工程；协作和版本控制比纯脚本麻烦。",
        "编程,复现",
        20,
    ),
    (
        "tablesgenerator",
        "tool",
        "Tables Generator",
        "https://www.tablesgenerator.com/",
        "表格画好直接导出 LaTeX，不用手数 & 和反斜杠。",
        "复杂合并单元格仍要手改；样式跟期刊模板对不齐。",
        "LaTeX,表格",
        21,
    ),
    (
        "clinicaltrials",
        "data",
        "ClinicalTrials.gov",
        "https://clinicaltrials.gov/",
        "全球临床试验注册库，看同靶点做到几期、入排怎么定。",
        "结果披露不全；中文试验去 ChiCTR 对照。",
        "临床试验,注册",
        14,
    ),
    (
        "chictr",
        "data",
        "中国临床试验注册中心",
        "https://www.chictr.org.cn/",
        "国内临床试验的注册信息，伦理批件和入组设计都在这儿。",
        "部分注册信息不完整，结果发表率低。",
        "临床试验,中文",
        15,
    ),
    (
        "addgene",
        "data",
        "Addgene",
        "https://www.addgene.org/",
        "质粒库，别人发表过的载体大多能在这里找到并申请。",
        "部分质粒要 MTA 或付费；运输清关要留时间。",
        "质粒,实验",
        16,
    ),
    (
        "osf",
        "data",
        "OSF",
        "https://osf.io/",
        "预注册、数据与材料一起存档，审稿人要原始材料时拿得出。",
        "国内访问慢；项目默认公开，涉密数据别放。",
        "预注册,数据存档",
        17,
    ),
    (
        "ted",
        "course",
        "TED",
        "https://www.ted.com/",
        "学术演讲的表达样本，学怎么把复杂事讲成十八分钟。",
        "剪辑过的舞台版，不等于学术报告；部分视频要订阅。",
        "演讲,英文",
        11,
    ),
    (
        "3blue1brown",
        "course",
        "3Blue1Brown",
        "https://www.3blue1brown.com/",
        "用动画讲线代、微积分和神经网络，直觉先立起来。",
        "英文；覆盖不完整，替代不了教材和习题。",
        "数学,英文",
        12,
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
