import sys, joblib, numpy as np, pandas as pd
from pathlib import Path
from sklearn.model_selection import train_test_split, StratifiedKFold, cross_val_predict
from sklearn.linear_model import LogisticRegression
from sklearn.isotonic import IsotonicRegression
from sklearn.metrics import brier_score_loss, log_loss, roc_auc_score, accuracy_score, recall_score, precision_score, f1_score
from sklearn.calibration import calibration_curve
from sklearn.base import clone
root=Path(sys.argv[2]); out=Path(__file__).parent
D=pd.read_csv(sys.argv[1]); D['gender']=D.gender.map({'Male':1,'Female':0})
for c,l,h in [('height',1.2,2.2),('weight',25,250),('pulse_rate',30,220),('glucose',.1,60)]: D.loc[~D[c].between(l,h),c]=np.nan
D['bmi']=D.weight/D.height**2
D['age_bmi']=D.age*D.bmi; D['age_fd']=D.age*D.family_diabetes; D['age_fh']=D.age*D.family_hypertension; D['bmi_gender']=D.bmi*D.gender
D['pulse_pressure']=D.systolic_bp-D.diastolic_bp; D['map']=(D.systolic_bp+2*D.diastolic_bp)/3
D['family_age']=D.age*D.family_hypertension; D['bmi_sbp']=D.bmi*D.systolic_bp
paths={'diabetic_quick':'phase15/diabetic_0.4.joblib','diabetic_detailed':'phase8/weighted_0.8.joblib','hypertensive_quick':'phase15/hypertensive_0.6.joblib','hypertensive_detailed':'phase9/detailed/weighted_0.7.joblib'}

from sklearn.metrics import confusion_matrix
rows=[]
for name,path in paths.items():
 a=joblib.load(root/path); y=D.diabetic.map({'Yes':1,'No':0}) if name.startswith('diabetic') else D.hypertensive.astype(int)
 tr,te=train_test_split(D.index,test_size=.2,stratify=y,random_state=42)
 target={'diabetic_quick':.4,'diabetic_detailed':.8,'hypertensive_quick':.6,'hypertensive_detailed':.7}[name]
 for fold,(i,j) in enumerate(StratifiedKFold(3,shuffle=True,random_state=71).split(tr,y.loc[tr])):
  u,v=tr[i],tr[j]; yt=y.loc[u].to_numpy(); ye=y.loc[v].to_numpy(); cv=StratifiedKFold(3,shuffle=True,random_state=42)
  p=sum(w*cross_val_predict(clone(m),D.loc[u,c],yt,cv=cv,method='predict_proba')[:,1] for (m,c),w in zip(a['models'],a['weights']))
  from sklearn.metrics import roc_curve
  fpr,tpr,ts=roc_curve(yt,p); ix=np.where(tpr>=target)[0]; k=ix[np.argmax((1-fpr[ix])*(1-yt.mean())+tpr[ix]*yt.mean())]; t=ts[k]
  q=sum(w*clone(m).fit(D.loc[u,c],yt).predict_proba(D.loc[v,c])[:,1] for (m,c),w in zip(a['models'],a['weights']))
  pred=q>=t; tn,fp,fn,tp=confusion_matrix(ye,pred).ravel()
  rows.append(dict(model=name,fold=fold+1,threshold=t,accuracy=accuracy_score(ye,pred),recall=recall_score(ye,pred),precision=precision_score(ye,pred,zero_division=0),f1=f1_score(ye,pred),auc=roc_auc_score(ye,q),tn=tn,fp=fp,fn=fn,tp=tp))
  pd.DataFrame(rows).to_csv(out/'folds.csv',index=False)
  print(rows[-1],flush=True)
r=pd.DataFrame(rows); r.groupby('model')[['accuracy','recall','precision','f1','auc']].agg(['mean','std']).to_csv(out/'summary.csv')
