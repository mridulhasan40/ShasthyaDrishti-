from pathlib import Path
import pandas as pd
import json, hashlib
from predict import load
ROOT=Path(__file__).parent
metrics=pd.read_csv(ROOT/'reports/verified_metrics.csv')
cal=pd.read_csv(ROOT/'research/16c/metrics.csv')
nested=pd.read_csv(ROOT/'research/16f/summary.csv',header=[0,1],index_col=0,skiprows=[2])
registry={}
for row in metrics.to_dict('records'):
    name=row['model']; artifact=load(name)
    row['roc_auc']=float(cal[(cal.model==name)&(cal.method=='original')].iloc[0].auc)
    registry[name]={'source_phase': '15' if name.endswith('quick') else ('8' if name.startswith('diabetic') else '9'), 'threshold':float(artifact['threshold']), 'weights':[float(w) for w in artifact['weights']], 'calibration_method':artifact.get('calibration_method','original'), 'sha256':hashlib.sha256((ROOT/'models'/f'{name}.joblib').read_bytes()).hexdigest(), 'historical_metrics':row, 'nested_validation':{k:{s:float(nested.loc[name,(k,s)]) for s in ['mean','std']} for k in ['accuracy','recall','precision','f1','auc']}}
(ROOT/'reports/model_registry.json').write_text(json.dumps(registry,indent=2))
