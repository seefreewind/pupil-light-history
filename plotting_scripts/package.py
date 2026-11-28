from pathlib import Path
import csv,json,hashlib,re
P=Path('/Volumes/硬盘2/Pupil-Light-History');V=P/'manuscript/Building_and_Environment_V5_Figures_Tables'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
checks=list(csv.DictReader((V/'FIGURE_TABLE_NUMERIC_AUDIT.tsv').open(),delimiter='\t'));assert all(x['Status']=='MATCH' for x in checks)
provs={n:sum(1 for _ in (V/n).open())-1 for n in ['FIGURE_DATA_PROVENANCE.tsv','TABLE_DATA_PROVENANCE.tsv']}
compliance='''# Building and Environment 图件规范核查

核查日期：2026-11-25（Asia/Shanghai）。

## 可访问的官方依据

[Elsevier artwork overview](https://www.elsevier.com/about/policies-and-standards/author/artwork-and-media-instructions/artwork-overview) 接受 PDF、EPS、TIFF 或 JPEG 等图件，推荐 Arial/Helvetica 等字体，并说明字体嵌入及图件编号要求。本包优先提供真正矢量 PDF，另供 SVG 编辑、600 DPI PNG 和 1000 DPI LZW TIFF。

[Elsevier artwork sizing](https://www.elsevier.com/en-in/about/policies-and-standards/author/artwork-and-media-instructions/artwork-sizing) 区分位图种类和分辨率；本项目的统计图以矢量 PDF 为首选，TIFF 按线图的 1000 DPI 输出。600 DPI PNG 是用户要求的预览及稿内嵌图格式，不将其替代为全部线图上传要求。

[Elsevier formats checklist](https://www.elsevier.com/about/policies-and-standards/author/artwork-and-media-instructions/artwork-formats-checklist) 用于核查独立图件、顺序编号、物理尺寸和图注。主图宽 189.23 mm；Arial 基础字号 8.5 pt，稿内按 180.34 mm 等比例嵌入，基础字号约 8.1 pt。PDF 保留文本与矢量线条，全部所用字体已嵌入；SVG 保留可编辑 text 元素；无整幅栅格伪装的 PDF。图注单独提供可编辑 DOCX。

## 期刊完整指南访问限制

[Building and Environment Guide for Authors](https://www.sciencedirect.com/journal/building-and-environment/publish/guide-for-authors) 在网页工具及直接请求中均返回 HTTP 403。请求正文可能包含站点外壳，不视为成功获取完整指南。访问记录和 HTML 位于 evidence/。不能据此宣称已核实期刊全部特定上传规格、组合图限制或投稿系统选项。作者应在实际投稿前核对可登录访问的最新指南。

## AI 相关政策

[Elsevier generative AI policy](https://www.elsevier.com/about/policies-and-standards/generative-ai-policies-for-journals) 当前区分说明性图件、数据可视化和原始研究图像，要求如实披露相应 AI 使用。本包为 Matplotlib 3.11.0 根据真实归档数据生成的程序图；ChatGPT/Codex（OpenAI）协助绘图代码及图注，不使用生成式图像工具制作科学结果。各主图图注注明参与方式和已知软件版本；服务 build 不可取得，已明确说明。原 Methods 与 AI 声明内容保持原样。作者仍须核查披露是否满足实际投稿时政策及人工监督要求，不能把本次自动审查视为作者签署。

## 已完成检查

五幅主图均含 PDF/SVG/600 DPI PNG/1000 DPI TIFF；九幅补充图均含 PDF/SVG/600 DPI PNG，另合并为九页 PDF。检查零线、方向颜色、全区间、标签、单位、面板顺序和嵌图比例。三张主表是可编辑 Word 表格，采用无纵线的简洁表式；表格与表注不分离。完整稿件 18 页、主表 3 页、图注 5 页经渲染检查，五个主图页另以完整分辨率查看。

ARTWORK_COMPLIANCE_STATUS = VERIFIED_ELSEVIER_GENERAL_REQUIREMENTS_JOURNAL_GUIDE_ACCESS_LIMITED
AUTHOR_APPROVAL_STATUS = PENDING
SUBMISSION_AUTHORIZATION = FALSE
'''
(V/'JOURNAL_ARTWORK_COMPLIANCE.md').write_text(compliance)
report=f'''# BENV V5 图表优化与核验报告

日期：2026-11-25。已完成五幅主图重绘、三张主表重构、完整 DOCX/Markdown 同步、九幅补充图及十三张补充数据表交付。**本轮没有新增科学分析、模型拟合、统计检验或推断区间。**

唯一主要比较保持为 M0−M1：**0.129042 mm，95% 条件区间 [0.108805, 0.149671] mm**；83 人、9,338 点，77 人改善、6 人变差、0 人不变。相对改善显示为 20.24%。数字均来自未舍入归档记录；未对三位小数 MAE 作差生成效应。

## 交付与历史保护

输入：`../Building_and_Environment_V4_Discussion/BENV_V4_Discussion_Revised_Manuscript.docx`。输出全部位于本目录；V4 及更早文件保持原样。核对历史清单共 3,092 条记录，其中包括冻结 61 项、主要真实结果 127 项、补充分析 136 项、工程补充 457 项、V2 570 项、V3 117 项、V4 74 项及保护基线 1,550 项。这些记录有重叠，不是 3,092 个独立文件。完成后再次核对保护基线 1,550 项，零变动。原清单未重写。

完整稿件为 `BENV_V5_Figures_Tables_Revised_Manuscript.docx` 与 `.md`。另交付主表 DOCX/XLSX、英文图注 DOCX、九页补充图 PDF、补充表 XLSX、独立图件、精确绘图输入、复跑代码、溯源与数值审计文件。原第十三张人口学表额外保留，无删减弱结果。

## 十一项裁决

| 项目 | 实际结果 |
|---|---|
| 1. Figure 1：真实分母和时间窗 | 完成。16,481 → 10,082；保留 6,399 排除支路；10,082 再分成 9,338 和 744；57 人/87 对明确是子集。六个历史光照点与当前光照、当前瞳孔分别标识；删除原折人数柱状图，换为训练参与者隔离示意。 |
| 2. Figure 2：唯一主要比较 | 完成。M0/MH/M1 与三种 post hoc 对照分组；M0−M1 位列配对森林图首行。空心点、虚线区分重拟合区间；原估计 0.129042 保持不变，0.125811 明确是重抽样均值。完整保留六名变差者。 |
| 3. Figure 3：方向性偏差 | 完成。加入实际当前 mEDI 双对数匹配图与容差界线；方向用橙圆/蓝方表示。M1 变暗偏差仍为 +0.192739 mm，区间约 [0.062881, 0.315602]；接近零的方向差不等于无偏。 |
| 4. Figure 4：时间与光谱比较 | 完成。两类比较分别分组、同一横轴。历史增益 0.121157/0.129042 mm，与三种光谱表征差值区分；直接使用保存的配对区间，未构造差异之差。 |
| 5. Figure 5：评价覆盖 | 完成。以全部 Field 为分母，744 用外部引线标注；61.2% 明确是结局可用条件下的 evaluation coverage。给出 10,082 点策略比较及完整/不完整历史两种子集。 |
| 6. Table 1：竞争性模型 | 完成。六种模型、光照输入、MAE、区间及分析身份完整保留；说明公开有界模型的训练拟合单位与 Ridge 目标不同。MHgeo MAE 0.499036 mm 保留为 post hoc。 |
| 7. Table 2：方向性区间 | 完成。五模型、两种方向及同人方向差，共十五组点估计和完整条件区间。单位与 signed error 定义、57 人/87 对、阈值、等权聚合写入表注。 |
| 8. Table 3：共同集合 | 完成。Part A 同时列出两种指标 MAE 和直接配对差值；Part B 列出两种指标内部的历史增益，均为相同 83 人/9,338 点。接近零的指标差显示四位小数。 |
| 9. 数据与授权 | 未发现虚构结果、未授权分析或历史结果改动。所有统计量复用归档；分布绘制仅作频数呈现，不开展推断或重新抽样。 |
| 10. 全部来源追溯 | 完成。图件溯源 {provs['FIGURE_DATA_PROVENANCE.tsv']:,} 条、表格溯源 {provs['TABLE_DATA_PROVENANCE.tsv']:,} 条，区分绘图输入、显示坐标/标签及全精度工作表单元格；原路径、字段、行号和 SHA256 可机械回读。补充 S1–S9、表 S1–S13 均实际存在。 |
| 11. 实际期刊规范 | 已核实 Elsevier 通用图件与 AI 政策；完整期刊指南返回 403，不能宣称全部期刊特定要求已核实。待作者实际投稿前确认。 |

## 保持不变的科学内容

标题、摘要、关键词、前言、方法科学内容、讨论科学内容、结论、伦理、数据代码可用性、AI 声明和参考文献文字逐段一致。稿件只更改 5 段图注、3 个表题、3 段表注，另对 Results 中 S4 的一句描述作必要一致性修改：新 S4 展示归档重拟合分布和两类区间，未重新生成条件 bootstrap 分布。共 12 段变更；完整前后文见 `MANUSCRIPT_CHANGELOG.tsv`。其余正文未改写。

显示差异分类：0.129 与 0.129042 是显示精度；30 秒原 9,667 点与共同 9,338 点是评价集合差异；原主要 M0 的 0.637530 与回退完整子集静态 S 的 0.641519 是训练集合/策略定义不同；0.125811 是重拟合抽样均值，不是新的主要点估计。未通过改正文数值迁就绘图。

## 补充材料、范围和缺失

九幅补充图全部按实际历史编号保留：S1 匹配质量；S2 由光照与配对规则选择的 SP001 真实时间序列；S3 有界模型；S4 重拟合；S5 配对严格度；S6 其他稳健性；S7 范围及全部八个低于 1 mm 的预测；S8–S9 派生面积。S2 在无效光照处使用缺失值断线，不填补光谱饱和，不添加场景标签。S5/S9 标注每规格独立人数与配对数，明确原 30 秒集合 9,667 点；S6 共同窗口比较明确 9,338 点。面积结果不是独立测量或独立验证。

读取旧补充 PDF 时先尝试 MinerU；本机 CLI 不兼容旧参数，当前 parse 命令提示本地服务未运行，未返回内容。对这个九页数字 PDF 改用 PyMuPDF 提取 Markdown 与逐页渲染；失败与回退记录保存在 evidence/。没有据此重算科学结果。

## 数值与可视检查

`FIGURE_TABLE_NUMERIC_AUDIT.tsv` 的 {len(checks)} 项汇总核验全部匹配，包含全部溯源数值回读、XLSX 全部源单元格对照、主要人数与方向、Word 表/嵌图数量、矢量真实性、字体嵌入、SVG text、PNG/TIFF 分辨率及历史保护。全精度值仍保存在源 TSV/JSON；XLSX 按 Excel 数值精度存储并回读核验，无单元格错误。

最终完整稿件 18 页逐页查看，主图所在第 6、8、10、12、13 页另以完整页面图检查。三张主表在第 7、9、11 页，均保持完整、表注跟随；另有主表 3 页和独立图注 5 页的渲染核验。图像保持等比例，无标签裁切、区间漏画、主图图注分离或错误零线。审阅过全部补充图及 16 张工作表预览。渲染 PDF 位于 qa/，仅作为内部检查材料；主稿交付以 DOCX 为准。

## 复跑与待人工确认

运行 `plotting_scripts/run_v5.sh` 可重现图、表、稿件及机械核验。入口只读历史资产，不调用历史分析入口，不拟合模型、不生成随机抽样；使用当前安装的工作区文档/表格运行时。软件版本、源文件哈希和绘图参数在 evidence/、qa/ 与脚本中保存。旧 bootstrap 种子 20261124/20261126 只是所复用结果的属性，本轮不产生新科学随机数。

作者仍须完成科学内容及完整投稿包的人工批准；登录核对最新期刊指南、图件上传选项与 AI 服务版本披露。基金、伦理适用性、作者贡献和其他既有待确认事项保持原稿状态。本轮未代作者签署、未投稿。

```text
FIGURE_REVISION_STATUS = COMPLETE
TABLE_REVISION_STATUS = COMPLETE
NUMERICAL_CONSISTENCY_STATUS = VERIFIED_MATCH
SCIENTIFIC_RESULTS_STATUS = UNCHANGED
INTRODUCTION_STATUS = PRESERVED
DISCUSSION_STATUS = PRESERVED
NEW_SCIENTIFIC_ANALYSIS = NOT_EXECUTED
MODEL_REFITTING = NOT_EXECUTED
ARTWORK_COMPLIANCE_STATUS = VERIFIED_ELSEVIER_GENERAL_REQUIREMENTS_JOURNAL_GUIDE_ACCESS_LIMITED
AUTHOR_APPROVAL_STATUS = PENDING
SUBMISSION_AUTHORIZATION = FALSE
```
'''
(V/'FIGURE_TABLE_REVISION_REPORT_CN.md').write_text(report)
# Compact reviewed-page record. This records the actual visual review performed in this session.
qa={'manuscript_pages':18,'main_figure_pages_reviewed_full_size':[6,8,10,12,13],'main_table_pages':[7,9,11],'standalone_main_tables_pages':3,'standalone_figure_legends_pages':5,'supplementary_figures':9,'workbook_previews':16,'review':'All final manuscript pages reviewed in page montages; figure pages additionally opened individually. Captions/tables kept with their content; no clipping after iteration.','scientific_results':'unchanged','author_approval':'pending'}
(V/'qa/VISUAL_REVIEW.json').write_text(json.dumps(qa,indent=2))
print('Verified package; generating SHA256 manifest. Primary delta 0.129042 mm [0.108805,0.149671].',flush=True)
# Machine-readable manifest excludes itself and macOS sidecars, runtime symlink and transient bytecode.
rows=[]
for f in sorted(V.rglob('*')):
 if not f.is_file() or f.name.startswith('._') or '__pycache__' in f.parts or 'node_modules' in f.parts or f.name=='SHA256_MANIFEST.tsv':continue
 rows.append(dict(path=str(f.relative_to(V)),bytes=f.stat().st_size,sha256=sha(f)))
with (V/'SHA256_MANIFEST.tsv').open('w') as o:w=csv.DictWriter(o,fieldnames=['path','bytes','sha256'],delimiter='\t');w.writeheader();w.writerows(rows)

