"""工具库第三批：专利、标准、实验与仪器、中文数据，共 14 条。

前两批把「论文、写作、公开数据、课程」铺开了，但一个研究课题真正要用的
另外半边还空着：专利和标准（查新、写技术路线绕不开）、实验与图像（跑完
实验要处理数据）、中文微观数据（社科与公共政策）。

仍然一条一个用途，`caveat` 必填。专利与标准这类站点普遍要注册或有下载
额度，代价写清楚，别让人点进去才发现用不了。
"""

import sqlalchemy as sa

from alembic import op

revision = "111_toolbox_batch3"
down_revision = "110_toolbox_more_items"
branch_labels = None
depends_on = None

SEED: tuple[tuple[str, str, str, str, str, str, str, int], ...] = (
    # slug, category, name, url, summary, caveat, tags, sort_order
    (
        "cnipa-patent",
        "finder",
        "国家知识产权局专利检索及分析系统",
        "https://pss-system.cponline.cnipa.gov.cn/",
        "105 个国家与地区的专利，同族、引证、法律状态一次查齐。",
        "要注册并邮箱验证；术语多，第一次用先看帮助中心。",
        "专利,中文",
        10,
    ),
    (
        "std-samr",
        "finder",
        "全国标准信息公共服务平台",
        "https://std.samr.gov.cn/",
        "国标、行标、地标的题录都在这儿，先确认标准号有没有作废。",
        "多数只给题录与部分全文，正式文本常要另行购买。",
        "标准,国标",
        11,
    ),
    (
        "espacenet",
        "finder",
        "Espacenet",
        "https://worldwide.espacenet.com/",
        "欧洲专利局的全球库，同族和引证关系看得清楚。",
        "界面偏专业；法律状态以各国官方登记为准，别只看这里。",
        "专利,全球",
        12,
    ),
    (
        "lens",
        "finder",
        "Lens.org",
        "https://www.lens.org/",
        "专利和论文放在一张表里查，做技术综述能省一遍检索。",
        "免费版导出和保存有额度，深用要注册订阅。",
        "专利,学术",
        13,
    ),
    (
        "r-project",
        "tool",
        "R",
        "https://www.r-project.org/",
        "免费统计与绘图，能跑的方法比菜单软件多得多。",
        "要写代码；包升级会让旧脚本报错，记得锁版本。",
        "统计,编程",
        11,
    ),
    (
        "fiji",
        "tool",
        "Fiji（ImageJ）",
        "https://imagej.net/software/fiji/",
        "显微图、胶片、电泳图的测量与批处理，科研图像的老工具。",
        "插件文档散在各处；批量脚本得自己写。",
        "图像分析,实验",
        12,
    ),
    (
        "biorender",
        "tool",
        "BioRender",
        "https://www.biorender.com/",
        "机制图和实验流程的素材库，画图不用从零拼。",
        "免费版带水印、导出尺寸受限，订阅不便宜。",
        "绘图,机制图",
        13,
    ),
    (
        "protocols",
        "tool",
        "protocols.io",
        "https://www.protocols.io/",
        "别人跑通的实验步骤，参数和耗材都写在里面。",
        "不少协议要机构订阅；中文协议很少。",
        "实验,协议",
        14,
    ),
    (
        "geodata",
        "data",
        "国家地球系统科学数据中心",
        "https://www.geodata.cn/",
        "地理、生态、气象的国内数据集，按流域和区域找。",
        "部分数据集要实名申请；下载慢，用前先看分辨率。",
        "地理,生态",
        7,
    ),
    (
        "cma-data",
        "data",
        "中国气象数据网",
        "https://data.cma.cn/",
        "地面站、雷达、卫星的气象观测，做气候分析从这里取。",
        "注册后仍分免费与收费；长序列要单独申请。",
        "气象,观测",
        8,
    ),
    (
        "pku-opendata",
        "data",
        "北京大学开放研究数据平台",
        "https://opendata.pku.edu.cn/",
        "高校调查与社科数据的存档，不少能直接下载。",
        "部分数据仅校内可用；元数据整理得参差。",
        "社科,高校",
        9,
    ),
    (
        "chfs",
        "data",
        "中国家庭金融调查（CHFS）",
        "https://chfs.swufe.edu.cn/",
        "家庭资产、负债与信贷的全国调查，研究家庭金融常用。",
        "申请制，部分年份不公开；问卷改版要对齐变量。",
        "家庭金融,微观数据",
        10,
    ),
    (
        "xuetangx",
        "course",
        "学堂在线",
        "https://www.xuetangx.com/",
        "清华牵头的中文慕课，理工与研究方法课比综合平台全。",
        "认证证书收费；部分课程只开一学期，回放会关。",
        "中文课程,慕课",
        7,
    ),
    (
        "smartedu",
        "course",
        "国家智慧教育平台",
        "https://www.smartedu.cn/",
        "官方免费课程与教材资源，基础课和通识课最全。",
        "偏基础与职教，科研方法类很少。",
        "免费,通识",
        8,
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
