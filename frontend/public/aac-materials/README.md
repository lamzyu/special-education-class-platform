# AAC 中文适配资料

本项目在原有三类资料的基础上，用原包中已提供的 ARASAAC 图形重排简体中文词项，扩展课堂、生活、社区与自主表达主题。中文正文、目录和版式为本项目适配；并非 ARASAAC 官方中文版本，也不是对原 PDF 每一页的逐字翻译。

## 资料范围

- 核心词沟通板：3 页，包含 12 格起步板、24 格扩展板、交流伙伴说明。
- 表达卡与选择卡：7 页，包含选择、求助、感受、课堂、生活社区、社交六组词卡及使用说明。
- 多页沟通本：10 页，包含九个主题页及使用说明；每个主题页顶部固定“我、想要、不要、帮帮我”。
- 100 个图形词项保存在 symbols/，中文标注与原文件、页码、图片索引见 symbols.json。catalog.json 提供页数、主题、词项、预览路径和 PDF 校验哈希。

所有资料均可本地浏览和下载，A4 横向打印。交流伙伴说明包含示范、等待、确认与回应、剪裁装订、个体化和观察。需要读写支持时由伙伴读出词项并配合图形，不能要求使用者先识字才能沟通；图形意义与访问方式仍须结合个人情况确认。

## 来源与署名

图形作者：Sergio Palao。图形来源：ARASAAC（https://arasaac.org/）。图形归属：西班牙阿拉贡政府。沿用原材料标注的 CC BY-NC-SA，适配材料同样署名、非商业使用、相同方式共享。许可说明：https://creativecommons.org/licenses/by-nc-sa/4.0/ 。

原始编排及适配者署名按原包保留：

- core-board.pdf：Fabiani Eggers（@materiaisadaptadosfabi）。原资料入口 https://arasaac.org/materials/en/2979 。
- communication-cards.pdf：Comunica con me（https://www.comunicaaconme.com/）。原资料入口 https://static.arasaac.org/materials/5503/es/ES_core_vocabulary_basic.pdf 。
- communication-book.pdf：Fabiani M. Eggers、Renata Bonotto；封面另注明源自 AACCHICKS / Dynamic Therapy Associates and DTA Schools 的翻译适配。原资料入口 https://static.arasaac.org/materials/4572/es/arasaac_mini_libro_comunicacion.pdf 。

原 PDF 原样保存在 originals/ 供溯源与比对。本次从这些本地文件提取图形，没有调用在线图库，也没有获取或声称新增图形授权。页面不再把中文适配内容标为原作者的逐字译本。图形有些含原有约定符号，不代表不经学习即可理解。

## 维护

在项目根目录运行 `python scripts/build_aac_chinese.py`。依赖 reportlab、pypdf、pypdfium2、Pillow。Windows 优先嵌入系统黑体，避免打印端缺少中文字库；非 Windows 回退字体需在目标环境再次核对。构建同时更新页面 materials.json、PDF、20 张逐页预览及图形目录；不要只改页数而不重新生成 PDF。
