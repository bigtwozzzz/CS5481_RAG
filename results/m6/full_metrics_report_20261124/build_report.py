import sys,json,csv,hashlib,html,statistics,re
from pathlib import Path
from collections import Counter,defaultdict
ROOT=Path(__file__).resolve().parents[3];sys.path.insert(0,str(ROOT))
from scripts.m6_evaluation.summarize_run import summarize_generation,summarize_scores,percentile
from scripts.m5_generation.batch import load_a_run
from scripts.m5_generation.validator import validate_citations
OUT=Path(__file__).resolve().parent
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
load=lambda p:json.loads(Path(p).read_text())
def rate(n,d):return {'n':n,'d':d,'value':n/d if d else None}
def lat(xs):
 return {'n':len(xs),'p50_ms':percentile(xs,.5),'p95_ms':percentile(xs,.95)} if xs else None
def metrics(q,chunks,normalize=True):
 clean=(lambda s:' '.join(s.split())) if normalize else (lambda s:s)
 units=q['gold_evidence'];covered=[any(c['document_id']==u['document_id'] and clean(u['quote']) in clean(c['text']) for c in chunks) for u in units]
 first=next((i for i,c in enumerate(chunks,1) if any(c['document_id']==u['document_id'] and clean(u['quote']) in clean(c['text']) for u in units)),None)
 return {'hit':int(any(covered)),'recall':sum(covered)/len(units),'complete':int(all(covered)),
 'mrr':1/first if first else 0,'doc_hit':int(any(c['document_id'] in {u['document_id'] for u in units} for c in chunks))}
SETS=[('dev','开发集 · 最新 C 重跑','m6_dev_C_hybrid_k5_skip_20261124T084732Z','m5_dev.json','m5_runs/d_dev_retrieval/C_hybrid_k5_skip'),
 ('holdout','保留集 · 原 C 冻结方案','m6_holdout_20261122T180540','m5_holdout.json','m5_runs/m6_holdout_20261122T180540/C_hybrid_k5_skip')]
report={'schema_version':'m6_full_metrics_report.v1','generated_date':'2026-11-24','datasets':{},'input_hashes':{},'audit_problems':[]}
for key,title,name,goldfile,evfolder in SETS:
 run=ROOT/'m5_runs'/name;scorepath=ROOT/'results/m6'/name/'scores'
 gold={x['id']:x for x in load(ROOT/'data/evaluation'/goldfile)}
 manifest,items=load_a_run(ROOT/evfolder,max_items=len(gold))
 evidence={x['record']['id']:x['packed'] for x in items}
 assert set(evidence)==set(gold)
 raw=[];packed=[];literal_raw=[];literal_packed=[];rtimes=[];retrieval_errors=0;missing=[];format_only=[]
 for item in items:
  qid=item['record']['id'];q=gold[qid];p=item['packed'];r=p['retrieval']
  retrieval_errors+=item['record']['status']=='ERROR'
  rtimes.append(r['timing_ms']['total'])
  if not q['answerable']:continue
  selected=[c for c in r['results'] if c['chunk_id'] in p['selected_chunk_ids']]
  a=metrics(q,r['results']);b=metrics(q,selected);raw.append(a);packed.append(b)
  la=metrics(q,r['results'],False);lb=metrics(q,selected,False);literal_raw.append(la);literal_packed.append(lb)
  if b['complete'] and not lb['complete']:format_only.append(qid)
  if not b['complete']:missing.append(qid)
 retrieval={'raw':{k:rate(sum(x[k] for x in raw),len(raw)) for k in raw[0]},
  'packed':{k:rate(sum(x[k] for x in packed),len(packed)) for k in packed[0]},
  'literal_raw':{k:rate(sum(x[k] for x in literal_raw),len(raw)) for k in raw[0]},
  'literal_packed':{k:rate(sum(x[k] for x in literal_packed),len(packed)) for k in packed[0]},
  'format_only_difference_ids':format_only,'match_rule':'Same reference document and complete case-sensitive quote after whitespace normalization; literal matching retained separately.',
  'missing_complete_ids':missing,'latency':lat(rtimes),'errors':rate(retrieval_errors,len(items)),
  'gold_quote_count':sum(len(q['gold_evidence']) for q in gold.values()),'config':manifest['config']}
 dataset={'title':title,'run_id':name,'request_count':len(gold),'answerable_count':len(raw),'unanswerable_count':len(gold)-len(raw),
 'retrieval':retrieval,'protocols':{},'items':[],
 'scope_note':'2026-11-24 在保留集结果已知后重复生成；不是新的独立测试，也未替换原冻结记录。' if key=='dev' else '原 C/Hybrid 的 2026-11-22 保留集批次；与后续开发集重跑分开。'}
 predictions={};scoremaps={};actual_question_count=len(gold)
 for g in ['G0','G1','G2']:
  summary=summarize_generation(run/g);scores=summarize_scores(scorepath/f'{g}.csv')
  assert summary['ledger_verified'] and not summary['ledger_problems'] and not scores['check_problems']
  assert scores['official_rows']==len(gold)
  m=load(run/g/'run.json')
  assert m['predictions_sha256']==sha(run/g/'predictions.jsonl')
  preds=[json.loads(l) for l in (run/g/'predictions.jsonl').read_text().splitlines()]
  assert {x['id'] for x in preds}==set(gold)
  with (scorepath/f'{g}.csv').open(encoding='utf-8-sig',newline='') as f:
   rows=[x for x in csv.DictReader(f) if x['primary_label']]
  scored={x['id']:x for x in rows};predictions[g]={x['id']:x for x in preds};scoremaps[g]=scored
  labels=Counter(x['adjudication'] if x['disputed']=='YES' else x['primary_label'] for x in rows)
  per_stage=defaultdict(list);stage_calls=Counter();stage_in=Counter();stage_out=Counter()
  physical=[];pipeline_times=[];reconstructed=[];reviews=[];quote_failures=0;located=0;failures=[];repairs=0;repair_pass=0;macro=[];quote_claims=0
  for x in preds:
   qid=x['id'];p=run/g/x['pipeline_file'];assert sha(p)==x['pipeline_sha256'];pipe=load(p)
   assert pipe['request_id']==x['request_id']==evidence[qid]['retrieval']['request_id']
   assert pipe['answer']==x['answer'] and pipe['status']==x['status']
   assert pipe['evidence_chunk_ids']==evidence[qid]['selected_chunk_ids']
   if g!='G0' and x['claims']:
    for claim in x['claims']:
     v=validate_citations(claim,pipe['answer_record']['evidence']);quote_failures+=v['citation_checks']!='pass';located+=len(v['located_quotes']);quote_claims+=1
   if pipe.get('timing_ms',{}).get('total') is not None:pipeline_times.append(pipe['timing_ms']['total'])
   local_calls=pipe.get('api_calls',[]);physical.extend(local_calls)
   reconstructed.append(evidence[qid]['retrieval']['timing_ms']['total']+sum(c['latency_ms'] for c in local_calls))
   for c in local_calls:
    stage=c['stage'];per_stage[stage].append(c['latency_ms']);stage_calls[stage]+=1
    if c['input_tokens'] is not None:stage_in[stage]+=c['input_tokens']
    if c['output_tokens'] is not None:stage_out[stage]+=c['output_tokens']
    if c['error_code']:failures.append({'id':qid,'code':c['error_code'],'stage':stage})
   for a in pipe.get('attempts',[]):
    if a.get('review'):reviews.append(a['review'])
   if pipe['repair_used']:
    repairs+=1;repair_pass+=pipe['status']!='ERROR' and pipe['gate']=='AUTOMATIC_REVIEW_PASSED'
   row=scored[qid]
   if gold[qid]['answerable'] and row['system_failure']=='NO':
    marks=[v.split('=')[1] for v in row['fact_marks'].split(';') if v]
    macro.append(marks.count('PRESENT')/len(marks))
  nanswer=sum(gold[r['id']]['answerable'] for r in rows)
  pn=labels['CORRECT'];n=len(rows);nu=n-nanswer
  p_data={'scores':scores,'labels':{k:rate(labels[k],n) for k in ['CORRECT','CORRECT_REFUSAL','PARTIAL','FACTUAL_ERROR','FALSE_REFUSAL','INCOMPLETE_REFUSAL','NO_HIT','ERROR']},
   'correct_among_answerable':rate(pn,nanswer),'correct_refusal_rate':rate(labels['CORRECT_REFUSAL'],nu),'false_refusal_rate':rate(labels['FALSE_REFUSAL'],nanswer),
   'fact_macro':rate(sum(macro),len(macro)),'irrelevant_facts':sum(int(x['irrelevant_fact_count']) for x in rows),
   'citation_quote_validation':rate(quote_claims-quote_failures,quote_claims) if g!='G0' else rate(0,0),'located_quote_count':located,
   'independent_all_claim_semantic_support':None,
   'generation':summary,'batch_wall_ms':m['timing_ms']['total'],
   'stage_calls':dict(stage_calls),'stage_latency':{k:lat(v) for k,v in per_stage.items()},
   'stage_tokens':{k:{'input':stage_in[k],'output':stage_out[k]} for k in stage_calls},
   'api_error_rate':rate(len(failures),len(physical)),'failures':failures,
   'repair_rate':rate(repairs,n),'repair_gate_pass':rate(repair_pass,repairs),
   'review_pass':rate(sum(r.get('decision')=='PASS' for r in reviews),len(reviews)),
   'm5_pipeline_wall_latency':lat(pipeline_times) if len(pipeline_times)==n else None,
   'segment_sum_latency':lat(reconstructed),'measured_end_to_end_latency':None,
   'final_parse_failure_rate':rate(sum((x.get('error') or {}).get('code') in ['INVALID_JSON','INVALID_ANSWER_SCHEMA','INVALID_JUDGE_OUTPUT'] for x in preds),n),
   'final_validation_failure_rate':rate(sum((x.get('error') or {}).get('code') in ['CITATION_VALIDATION_FAILED','OUTPUT_LANGUAGE_MISMATCH','PUBLIC_CONTRACT_FAILED','CONTRACT_VALIDATION_FAILED'] for x in preds),n),
   'scoring_provenance':'已有评分表为 AI 辅助初评及个别用户裁决。reviewer 字段的 dev-scorer/holdout-scorer 不能证明独立真人身份；未完成全量独立人工复核。'}
  dataset['protocols'][g]=p_data
  for p in [run/g/'run.json',run/g/'predictions.jsonl',scorepath/f'{g}.csv']:
   report['input_hashes'][str(p.relative_to(ROOT))]=sha(p)
 for qid,q in gold.items():
  dataset['items'].append({'id':qid,'question':q['question'],'answerable':q['answerable'],'reference_answer':q['reference_answer'],
   'required_facts':[f['text'] for f in q['required_facts']],
   'protocols':{g:{'label':scoremaps[g][qid]['primary_label'],'fact_marks':scoremaps[g][qid]['fact_marks'],
    'citation_support':scoremaps[g][qid]['citation_support'],'notes':scoremaps[g][qid]['notes'],
    'answer':predictions[g][qid]['answer'],'system_status':predictions[g][qid]['status'],'repair_used':predictions[g][qid]['repair_used']} for g in ['G0','G1','G2']}})
 report['datasets'][key]=dataset
 for p in [ROOT/'data/evaluation'/goldfile,ROOT/evfolder/'run.json',ROOT/evfolder/'results.jsonl']:
  report['input_hashes'][str(p.relative_to(ROOT))]=sha(p)
(OUT/'full_metrics.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
payload=json.dumps(report,ensure_ascii=False).replace('</','<\\/')
template=r'''<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>M6 完整指标报告</title><style>
:root{--ink:#182526;--muted:#627271;--line:#dce4e2;--green:#08745b;--warm:#a36616;--bg:#f5f7f6}*{box-sizing:border-box}body{margin:0;background:var(--bg);font:15px/1.65 -apple-system,BlinkMacSystemFont,"PingFang SC",Arial,sans-serif;color:var(--ink)}header{background:#fff;border-bottom:1px solid var(--line)}.wrap{max-width:1240px;margin:auto;padding:32px 40px}h1{font-size:36px;line-height:1.3;margin:10px 0}h2{font-size:25px;margin:0 0 16px}h3{font-size:18px;margin:20px 0 10px}.eyebrow{letter-spacing:2px;font-size:12px;color:var(--green);font-weight:700}.muted,small{color:var(--muted)}nav{display:flex;flex-wrap:wrap;gap:20px;margin-top:20px}nav a{color:var(--green);text-decoration:none}.controls{display:flex;gap:16px;align-items:center;flex-wrap:wrap;margin-top:24px}select,button{font:inherit;padding:8px 12px;background:white;color:var(--ink);border:1px solid #b9c9c4;border-radius:4px}button{cursor:pointer}.scope{border-left:3px solid var(--warm);padding:12px 18px;background:#fff9ef;margin-top:24px}.stats{display:grid;grid-template-columns:repeat(4,1fr);gap:24px;border-block:1px solid var(--line);padding:25px 0;margin-top:26px}.stat strong{display:block;font-size:32px;line-height:1.3;color:var(--green)}section.block{background:white;padding:30px 32px;margin:22px 0;border:1px solid var(--line);border-radius:5px}.section-number{font-size:13px;color:var(--green);font-weight:700;letter-spacing:1px}table{width:100%;border-collapse:collapse;font-size:14px;margin:14px 0}th{text-align:left;color:var(--muted);font-weight:600;background:#f5f8f6}td,th{padding:12px 14px;border-bottom:1px solid var(--line);vertical-align:top}.scroll{overflow:auto}table td:first-child{min-width:195px}table th:not(:first-child){min-width:165px}.note{font-size:13px;color:var(--muted);margin-top:12px}.warn{color:var(--warm)}.good{color:var(--green);font-weight:600}.bar-row{display:grid;grid-template-columns:50px 1fr;gap:14px;align-items:center;margin:12px 0}.bar{height:35px;display:flex;background:#eef2f0}.bar span{display:flex;align-items:center;justify-content:center;font-size:13px;white-space:nowrap}.correct{background:#08745b;color:white}.refusal{background:#b8c9c2;color:#183b2e}.partial{background:#e8c284;color:#553711}.error{background:#c65a4d;color:white}.legend{display:flex;gap:20px;flex-wrap:wrap;font-size:13px;color:var(--muted)}.legend i{display:inline-block;width:10px;height:10px;margin-right:6px}details{border-bottom:1px solid var(--line);padding:14px 0}summary{cursor:pointer;font-weight:600}.answer{white-space:pre-wrap;background:#f5f8f6;padding:14px 18px;margin:12px 0;overflow-wrap:anywhere}.protocol-answer{margin:16px 0 24px}.label{font-size:12px;color:var(--green);margin-right:12px}code{font-size:12px;background:#eef2ef;padding:2px 5px;overflow-wrap:anywhere}.coverage{display:grid;grid-template-columns:1fr 1fr;gap:14px 30px;margin-top:18px}.coverage div{border-bottom:1px solid var(--line);padding-bottom:12px}footer{padding:25px 0;color:var(--muted);font-size:12px}.hidden{display:none}@media(max-width:720px){.wrap{padding:22px 18px}h1{font-size:28px}.stats{grid-template-columns:1fr 1fr}section.block{padding:22px 16px}.coverage{grid-template-columns:1fr}}@media print{body{background:white}.wrap{max-width:none;padding:12px}header .controls,nav,.no-print{display:none}section.block{break-inside:avoid;border:0;border-bottom:1px solid #ccc;border-radius:0;margin:0;padding:22px 0}h1{font-size:25px}h2{font-size:20px}.scope{background:white}.stats{gap:15px}table{font-size:11px}td,th{padding:7px}details:not([open]){display:none}}</style></head><body>
<header><div class="wrap"><div class="eyebrow">CS5481 · M6 EVALUATION</div><h1>知识库问答完整指标报告</h1><p class="muted">检索、回答、引用、拒答、可靠性与效率。所有结果带分母，缺失记录与不适用项明确标注。</p><div class="controls"><label for="dataset">评估批次</label><select id="dataset"><option value="holdout">原 C／Hybrid · 保留集 25 题</option><option value="dev">最新 C／Hybrid · 开发集 15 题</option></select><button onclick="window.print()">打印／保存 PDF</button><span class="muted">数据整理：2026-11-24 · 本地离线报告</span></div><nav><a href="#retrieval">检索</a><a href="#answers">回答</a><a href="#citations">引用</a><a href="#refusal">拒答</a><a href="#reliability">可靠性</a><a href="#efficiency">效率</a><a href="#items">逐题记录</a></nav><div id="intro"></div></div></header><main class="wrap" id="content"></main><footer class="wrap">报告只读取已有运行记录和评分表，没有调用模型或覆盖原实验。浏览器打印可保存为 PDF。HTML 不含密钥或网关鉴权信息。</footer>
<script id="data" type="application/json">PAYLOAD</script><script>
const DATA=JSON.parse(document.getElementById('data').textContent);const P=['G0','G1','G2'];const E=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const num=x=>x==null?'未知':Number(x).toLocaleString('en-US',{maximumFractionDigits:2});const R=r=>!r||!r.d?'N/A（空分母）':`${num(r.n)}/${r.d} <small>(${(100*r.n/r.d).toFixed(2)}%)</small>`;const pair=r=>r?`${(r.p50_ms/1000).toFixed(3)} / ${(r.p95_ms/1000).toFixed(3)} 秒`:'未记录／不适用';
const table=(headers,rows)=>`<div class="scroll"><table><thead><tr>${headers.map(x=>`<th>${E(x)}</th>`).join('')}</tr></thead><tbody>${rows.map(r=>`<tr>${r.map(x=>`<td>${x}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`;
const block=(id,n,title,body)=>`<section class="block" id="${id}"><div class="section-number">${n}</div><h2>${title}</h2>${body}</section>`;
function render(){let d=DATA.datasets[document.getElementById('dataset').value],ps=d.protocols,N=d.request_count,A=d.answerable_count,U=d.unanswerable_count;
document.getElementById('intro').innerHTML=`<div class="scope"><strong>${E(d.title)}</strong><br>${E(d.scope_note)}<br><small>评分来源：AI 辅助初评及个别用户裁决，全量独立人工复核尚未完成。以下分数不是自动审核 PASS 的替代说法。</small></div><div class="stats"><div class="stat"><strong>${N}</strong>总请求</div><div class="stat"><strong>${A} + ${U}</strong>可答 + 不可答</div><div class="stat"><strong>${d.retrieval.gold_quote_count}</strong>可答题参考引文</div><div class="stat"><strong>${ps.G2.scores.fact_coverage_excluding_error.text}</strong>G2 必要事实覆盖</div></div>`;
let h='';h+=block('retrieval','01','检索与证据覆盖',`<p>配置：C / Hybrid / k=5，candidate_k=30，RRF=60，1,024 embedding-token 预算，skip-and-continue 新打包。</p>${table(['指标','原始 top-5 候选','打包后实际证据'],[['Hit@5',R(d.retrieval.raw.hit),R(d.retrieval.packed.hit)],['Evidence Recall@5 · 宏平均',R(d.retrieval.raw.recall),R(d.retrieval.packed.recall)],['Complete@5',R(d.retrieval.raw.complete),R(d.retrieval.packed.complete)],['MRR@5',d.retrieval.raw.mrr.value.toFixed(4),d.retrieval.packed.mrr.value.toFixed(4)],['Document Hit@5',R(d.retrieval.raw.doc_hit),R(d.retrieval.packed.doc_hit)]])}<p class="note">仅 ${A} 道可答题进入覆盖指标分母。按 M4 契约先规整换行及连续空白，再检查完整参考引文是否位于指定文章的完整片段内；保留大小写和标点，不接受自由语义改写。开发集原指标不受此处理影响。Recall 先逐题计算，再取平均。MRR 为首个覆盖片段的倒数排名，打包后按保留顺序计算。</p><p>${d.retrieval.missing_complete_ids.length?'打包后证据不完整：'+d.retrieval.missing_complete_ids.map(E).join('、'):'打包后所有可答题均保留完整指定参考引文。'}</p>${d.retrieval.format_only_difference_ids.length?`<p class="note warn">格式诊断：${d.retrieval.format_only_difference_ids.map(E).join('、')} 的段落换行在切分时合并为空格。未经空白规整的字面 Recall 为 ${R(d.retrieval.literal_packed.recall)}，不能将这个格式差异当成语义证据缺失。原字面结果保存在机器数据中，未修改原始记录。</p>`:''}`);
const labelNames={CORRECT:'完全正确',CORRECT_REFUSAL:'正确拒答',PARTIAL:'部分正确',FACTUAL_ERROR:'事实错误',FALSE_REFUSAL:'误拒',INCOMPLETE_REFUSAL:'拒答表述不完整',NO_HIT:'没有必要事实',ERROR:'系统失败'};
let bars=P.map(g=>`<div class="bar-row"><strong>${g}</strong><div class="bar">${[['CORRECT','correct'],['CORRECT_REFUSAL','refusal'],['PARTIAL','partial'],['FACTUAL_ERROR','error'],['ERROR','error'],['FALSE_REFUSAL','error']].filter(([l])=>ps[g].labels[l].n).map(([l,c])=>`<span class="${c}" style="width:${100*ps[g].labels[l].n/N}%" title="${labelNames[l]}">${ps[g].labels[l].n}</span>`).join('')}</div></div>`).join('');
h+=block('answers','02','最终答案评分',`<div class="legend"><span><i class="correct"></i>完全正确</span><span><i class="refusal"></i>正确拒答</span><span><i class="partial"></i>部分正确</span><span><i class="error"></i>事实／系统错误</span></div>${bars}${table(['评分指标',...P],[...Object.keys(labelNames).map(l=>[labelNames[l]+' · 全请求分母',...P.map(g=>R(ps[g].labels[l]))]),['可答题完全正确率',...P.map(g=>R(ps[g].correct_among_answerable))],['必要事实覆盖 · 微平均',...P.map(g=>{let r=ps[g].scores.fact_coverage_excluding_error;return R({n:r.numerator,d:r.denominator})})],['必要事实覆盖 · 宏平均',...P.map(g=>R(ps[g].fact_macro))],['必要事实遗漏',...P.map(g=>{let r=ps[g].scores.fact_omission_excluding_error;return R({n:r.numerator,d:r.denominator})})],['必要事实矛盾',...P.map(g=>{let r=ps[g].scores.fact_contradiction_excluding_error;return R({n:r.numerator,d:r.denominator})})],['额外、不相关事实 · 条数',...P.map(g=>num(ps[g].irrelevant_facts))]])}<p class="note">按含义核对主体、数量、单位、时间、近似和计划限定，不用答案字符串相等代替语义评分。错误仍留在全请求分母。宏平均写作“逐题覆盖分数之和／可答题数”，不是事实条数。</p>`);
h+=block('citations','03','引用定位、支持与覆盖',table(['指标',...P],[['已出现正确必要事实的引用覆盖',...P.map(g=>{let r=ps[g].scores.citation_coverage_excluding_error;return R({n:r.numerator,d:r.denominator})})],['全部必要事实中正确且有引用的比例',...P.map(g=>g==='G0'?'N/A':R({n:ps[g].scores.citation_coverage_excluding_error.numerator,d:ps[g].scores.fact_coverage_excluding_error.denominator}))],['主张的引用逐字定位检查通过',...P.map(g=>R(ps[g].citation_quote_validation))],['已定位引文条数',...P.map(g=>g==='G0'?'N/A':num(ps[g].located_quote_count))],['全部主张的独立人工语义支持率',...P.map(g=>'未建立独立人工逐主张标注')]])+`<p class="note">第一项仅统计 PRESENT 且语义正确的必要事实；遗漏事实不在它的分母内。第二项把遗漏事实纳入分母。逐字定位只证明引文真实存在，不证明主张一定受支持。G0 的引用指标为 N/A，不意味着答案没有引用。</p><p class="note">一条引用可支持多个事实；联合证据必须各自有支持且合起来覆盖事实。该规则来自 ANSWER_SCORING_v1.md。人工语义支持率没有完整独立标注，不能用 100% 定位通过率或自动 judge PASS 冒充。</p>`);
h+=block('refusal','04','拒答与部分回答',table(['指标',...P],[['不可答题正确拒答率',...P.map(g=>R(ps[g].correct_refusal_rate))],['可答题误拒率',...P.map(g=>R(ps[g].false_refusal_rate))],['PARTIAL · 单列',...P.map(g=>R(ps[g].labels.PARTIAL))],['ERROR · 不计正确拒答',...P.map(g=>R(ps[g].labels.ERROR))]])+`<p class="note">正确拒答必须明确说明材料缺少所问字段且不编造。材料里有答案但没检索到，不会把可答题变成不可答题。系统的 ANSWERED / INSUFFICIENT_SOURCES 状态也不是评分标签。</p>`);
h+=block('reliability','05','可靠性与修复',table(['指标',...P],[['检索请求错误率 · 共用证据批次',...P.map(()=>R(d.retrieval.errors))],['API 调用错误率 · 物理调用分母',...P.map(g=>R(ps[g].api_error_rate))],['最终解析／Schema 错误导致失败',...P.map(g=>R(ps[g].final_parse_failure_rate))],['最终引用／契约校验错误导致失败',...P.map(g=>R(ps[g].final_validation_failure_rate))],['修复触发率 · 题目分母',...P.map(g=>R(ps[g].repair_rate))],['修复后通过系统审核门',...P.map(g=>R(ps[g].repair_gate_pass))],['自动审核 PASS · 审核次数分母',...P.map(g=>R(ps[g].review_pass))],['调用账本校验',...P.map(g=>ps[g].generation.ledger_verified?'<span class="good">通过</span>':'未通过')]])+`<p class="note">没有触发修复时，修复后通过率为 N/A（0/0），不是 100%。修复后通过系统审核门不等于人工判定完全正确。解析／校验行仅统计这类错误导致最终失败的请求，不能解释成独立故障注入测试的检出率。</p>`);
const tokenrow=(g,stage)=>{let s=ps[g].stage_tokens[stage];return s?`${num(s.input)} / ${num(s.output)}`:'N/A'};
h+=block('efficiency','06','效率、用量与费用',table(['指标',...P],[['物理 API 调用次数',...P.map(g=>num(ps[g].generation.api_calls))],['生成调用 p50 / p95',...P.map(g=>pair(ps[g].stage_latency.generation))],['首次审核调用 p50 / p95',...P.map(g=>pair(ps[g].stage_latency.review))],['修复生成调用 p50 / p95',...P.map(g=>pair(ps[g].stage_latency.repair_generation))],['修复再审核调用 p50 / p95',...P.map(g=>pair(ps[g].stage_latency.repair_review))],['所有 API 调用 p50 / p95',...P.map(g=>{let s=ps[g].generation.call_latency_ms;return pair({p50_ms:s.p50,p95_ms:s.p95})})],['生成输入 / 输出 token',...P.map(g=>tokenrow(g,'generation'))],['审核输入 / 输出 token',...P.map(g=>tokenrow(g,'review'))],['修复生成输入 / 输出 token',...P.map(g=>tokenrow(g,'repair_generation'))],['修复审核输入 / 输出 token',...P.map(g=>tokenrow(g,'repair_review'))],['全部输入 / 输出 token',...P.map(g=>{let s=ps[g].generation.tokens;return `${num(s.input_tokens)} / ${num(s.output_tokens)}`})],['批次生成执行时间',...P.map(g=>(ps[g].batch_wall_ms/1000).toFixed(2)+' 秒')],['M5 流水线逐题实测 p50 / p95',...P.map(g=>pair(ps[g].m5_pipeline_wall_latency))],['完整端到端逐题实测 p50 / p95',...P.map(g=>'<span class="warn">未记录完整计时区间</span>')],['检索 + 各调用耗时之和 p50 / p95',...P.map(g=>pair(ps[g].segment_sum_latency))],['生成、审核与总费用',...P.map(g=>'<span class="warn">未知（无已核对价目快照）</span>')]])+`<p>共用检索批次 p50 / p95：<strong>${pair(d.retrieval.latency)}</strong>，分母 ${N} 次检索。包含编码及检索，不含模型加载与完整建索引。</p><p class="note">分段耗时合计是按同题“检索计时 + API 调用计时”重建的近似值，缺少打包、部分本地处理及其他开销，绝不能当成实测端到端延迟。G0/G1 未保存完整 M5 流水线墙钟计时。没有单独的打包耗时，显示为未记录；不能用整批时间除以题数冒充逐题 p50/p95。</p><p class="note">单次应用预算 8,192 token，安全余量 512；不是整个批次总预算，也不是网关已确认的上下文上限。账本按物理调用计一次，未叠加 attempts 内重复用量。费用未知不是零。</p>`);
h+=block('items','07','逐题答案与评分记录',`<p class="muted">点击展开原始最终答案、事实标注与评分备注。这里不展示被修复前的草稿作为最终答案。</p><div class="controls no-print"><label for="itemFilter">筛选</label><select id="itemFilter"><option value="all">全部题目</option><option value="answerable">可答题</option><option value="unanswerable">不可答题</option><option value="noncorrect">含部分正确或其他问题</option></select></div><div id="itemList">${d.items.map(q=>`<details data-kind="${q.answerable?'answerable':'unanswerable'}" data-problem="${P.some(g=>!['CORRECT','CORRECT_REFUSAL'].includes(q.protocols[g].label))}"><summary>${E(q.id)} · ${E(q.question)} <small> ${P.map(g=>g+': '+E(labelNames[q.protocols[g].label]||q.protocols[g].label)).join(' / ')}</small></summary><p><strong>参考答案：</strong>${E(q.reference_answer)}</p>${q.required_facts.length?`<p><strong>必要事实：</strong>${q.required_facts.map(E).join('；')}</p>`:''}${P.map(g=>{let p=q.protocols[g];return `<div class="protocol-answer"><strong>${g}</strong> <span class="label">${E(p.label)}</span><small>系统状态 ${E(p.system_status)} · 修复 ${p.repair_used?'是':'否'}</small><div class="answer">${E(p.answer)}</div><small>事实标注：${E(p.fact_marks)||'N/A'}<br>引用支持：${E(p.citation_support)}<br>备注：${E(p.notes)||'无'}</small></div>`}).join('')}</details>`).join('')}</div>`);
h+=block('coverage','08','指标覆盖与证据边界',`<div class="coverage"><div><strong class="good">已补算</strong><br>原始与预算后 Hit、Recall、Complete、MRR、文档命中；各 API 阶段 p50/p95、用量与修复情况。</div><div><strong class="warn">实测记录缺失</strong><br>完整端到端逐题计时、单独打包耗时。报告提供分段合计近似值，但没有冒充实测。</div><div><strong class="warn">独立人工审核未完成</strong><br>已有事实评分为初评；全部主张独立人工支持率尚未建立。自动审核与定位检查单独报告。</div><div><strong class="warn">计费未知</strong><br>没有已核对价格快照，因此不计算金额，也不使用零占位。</div></div><h3>G1 与 G2 的边界</h3><p>G1：结构化生成及引用硬校验，不做语义审核或修复。G2：在此基础上增加支持性、相关性审核及最多一次共享修复。审核通过不能证明答案完整或正确。</p><h3>来源及复核</h3><p>当前批次：<code>${E(d.run_id)}</code><br>评分规范：<code>documents/m6/ANSWER_SCORING_v1.md</code><br>原始记录：<code>m5_runs/${E(d.run_id)}/G0|G1|G2/</code><br>评分表：<code>results/m6/${E(d.run_id)}/scores/</code></p><details><summary>查看输入文件指纹与计算方法</summary><p>百分位采用线性插值，位置为 (n−1)×p。Recall 为逐题参考引文覆盖率宏平均。原始分数、缺失项和本报告机器数据同时保存在 full_metrics.json。</p><div class="answer">${E(JSON.stringify(DATA.input_hashes,null,2))}</div></details>`);
document.getElementById('content').innerHTML=h;document.getElementById('itemFilter').addEventListener('change',e=>{document.querySelectorAll('#itemList details').forEach(el=>{let v=e.target.value;el.classList.toggle('hidden',v!=='all'&&(v==='noncorrect'?el.dataset.problem!=='true':el.dataset.kind!==v))})});}
document.getElementById('dataset').addEventListener('change',render);render();
</script></body></html>'''
(OUT/'M6_完整指标报告.html').write_text(template.replace('PAYLOAD',payload))
print('Report built:',OUT)
for k,d in report['datasets'].items():
 print(k,'retrieval',d['retrieval']['raw'],d['retrieval']['packed'])
 for g,p in d['protocols'].items():print(k,g,'labels',{l:r['n'] for l,r in p['labels'].items()},'stage calls',p['stage_calls'])
