import json
from pathlib import Path
p=Path('data/generative/corpus.json'); p.parent.mkdir(parents=True,exist_ok=True)
docs=[
'Clean water supports human health. Water quality should be measured before selecting a treatment method.',
'Solar panels convert sunlight into electricity. Their output varies with weather and installation conditions.',
'Wind turbines convert moving air into electrical energy. Site selection requires local wind measurements.',
'Scientific hypotheses are tentative explanations. Experiments can provide evidence for or against a hypothesis.',
'Education helps people develop skills and knowledge. Learning outcomes depend on many factors.',
'Food security requires reliable access to nutritious food. Storage and distribution are important considerations.',
'Human cooperation can help communities solve shared problems. Decisions should respect individual rights.',
'Energy efficiency reduces energy required for a task. Measure consumption before and after an improvement.',
'An observation is not necessarily proof of a causal relationship. Alternative explanations deserve consideration.',
'A research plan should identify a question, a method, and criteria for evaluating results.',
'Batteries store energy in chemical form. Capacity and operating conditions affect their performance.',
'Environmental monitoring helps identify changes over time. Measurements should include uncertainty.',
'An emergency plan should identify responsibilities and communication methods. Review the plan regularly.',
'Reliable evidence requires careful measurement and transparent methods. Claims should be open to review.',
'A small pilot can reveal practical limitations before a larger project begins. Results may not generalize.',
'Human oversight is important when automated systems influence decisions. Operators should retain control.',
'Knowledge can change when new evidence becomes available. Corrections should be documented clearly.',
'Compare alternatives using relevant constraints. Unknown costs should not be treated as zero.',
'Public health research examines factors that affect communities. Privacy and informed consent matter.',
'An AI language model predicts tokens from context. Generated text can contain mistakes and needs review.'
]
if not p.exists(): p.write_text(json.dumps(docs,indent=2)); print('Starter corpus created; review before training.')
else: print('Existing corpus preserved.')
