import sys
import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.metrics import confusion_matrix,accuracy_score,recall_score,precision_score,f1_score
from predict import score,predict,load,BASE,CLINICAL,ROOT
D=pd.read_csv(sys.argv[1]); D['gender']=D.gender.map({'Male':1,'Female':0})
for c,l,h in [('height',1.2,2.2),('weight',25,250),('pulse_rate',30,220),('glucose',.1,60)]: D.loc[~D[c].between(l,h),c]=np.nan
ref=pd.read_csv(ROOT/'research/16c/metrics.csv'); rows=[]
for disease in ['diabetic','hypertensive']:
 y=D.diabetic.map({'Yes':1,'No':0}) if disease=='diabetic' else D.hypertensive.astype(int)
 tr,te=train_test_split(D.index,test_size=.2,stratify=y,random_state=42)
 for mode in ['quick','detailed']:
  name=f'{disease}_{mode}'; cols=BASE+(CLINICAL if mode=='detailed' else []); p,f=score(name,D.loc[te,cols]); yy=y.loc[te]; tn,fp,fn,tp=confusion_matrix(yy,f,labels=[0,1]).ravel(); r=dict(model=name,accuracy=accuracy_score(yy,f),recall=recall_score(yy,f),precision=precision_score(yy,f),f1=f1_score(yy,f),tn=tn,fp=fp,fn=fn,tp=tp,threshold=load(name)['threshold']); old=ref[(ref.model==name)&(ref.method=='original')].iloc[0]; assert all(np.isclose(r[k],old[k]) for k in ['accuracy','recall','precision','f1']); rows.append(r)
  example=dict(age=45,gender='Female',height=1.65,weight=65,family_diabetes=0,family_hypertension=0,cardiovascular_disease=0,stroke=0)
  if mode=='detailed': example.update(pulse_rate=75,glucose=6,systolic_bp=120,diastolic_bp=80)
  assert isinstance(predict(example,disease,mode)['screening_flag'],bool)
  try: predict({**example,'age':-1},disease,mode)
  except ValueError: pass
  else: raise AssertionError('invalid age accepted')
pd.DataFrame(rows).to_csv(ROOT/'reports/verified_metrics.csv',index=False); print(pd.DataFrame(rows).to_string(index=False))
