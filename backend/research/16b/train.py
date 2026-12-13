import sys, pathlib, numpy as np,pandas as pd,joblib
from sklearn.model_selection import train_test_split,StratifiedKFold,cross_val_predict
from sklearn.pipeline import make_pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.metrics import precision_recall_curve,confusion_matrix,roc_auc_score
out=pathlib.Path(__file__).parent
D=pd.read_csv(sys.argv[1]); D.gender=D.gender.map({'Male':1,'Female':0})
for c,l,h in [('height',1.2,2.2),('weight',25,250),('pulse_rate',30,220),('glucose',.1,60)]: D.loc[~D[c].between(l,h),c]=np.nan
D.loc[D.systolic_bp<=D.diastolic_bp,['systolic_bp','diastolic_bp']]=np.nan
D['bmi']=D.weight/D.height**2; D['age_bmi']=D.age*D.bmi; D['pulse_pressure']=D.systolic_bp-D.diastolic_bp; D['map']=(D.systolic_bp+2*D.diastolic_bp)/3
base=['age','gender','height','weight','bmi','family_diabetes','family_hypertension','cardiovascular_disease','stroke']; rows=[]
from sklearn.base import clone
from sklearn.metrics import roc_curve
from sklearn.ensemble import RandomForestClassifier
for target,mode,floor in [('diabetic','quick',.45),('diabetic','detailed',.8),('hypertensive','quick',.6),('hypertensive','detailed',.7)]:
 y=(D[target].map({'Yes':1,'No':0}) if target=='diabetic' else D[target].astype(int)).to_numpy()
 tr,te=train_test_split(np.arange(len(D)),test_size=.2,stratify=y,random_state=42)
 cols=base+(['glucose','pulse_rate','systolic_bp','diastolic_bp','pulse_pressure','map'] if mode=='detailed' else [])+['age_bmi']; X=D[cols].to_numpy()
 first=make_pipeline(SimpleImputer(strategy='median'),StandardScaler(),LogisticRegression(C=.3,max_iter=1000))
 second=make_pipeline(SimpleImputer(strategy='median'),GradientBoostingClassifier(n_estimators=50,max_depth=2,min_samples_leaf=15,random_state=42))
 def fit_pair(a):
  inner=StratifiedKFold(3,shuffle=True,random_state=71)
  p=cross_val_predict(first,X[a],y[a],cv=inner,method='predict_proba')[:,1]
  f,r,t=roc_curve(y[a],p); gate=t[np.where(r>=.95)[0][0]]
  subset=a[p>=gate]; return clone(first).fit(X[a],y[a]),clone(second).fit(X[subset],y[subset]),gate
 def predict(pair,a):
  m,n,g=pair; p=m.predict_proba(X[a])[:,1]; q=n.predict_proba(X[a])[:,1]; return p,q,p>=g
 p=np.zeros(len(tr)); q=p.copy(); g=np.zeros(len(tr),bool)
 for a,b in StratifiedKFold(3,shuffle=True,random_state=42).split(X[tr],y[tr]):
  p[b],q[b],g[b]=predict(fit_pair(tr[a]),tr[b])
 pair=fit_pair(tr); pt,qt,gt=predict(pair,te)
 candidates=[]
 for w in [0,.25,.5,.75,1]:
  score=np.where(g,w*p+(1-w)*q,-1); pr,re,th=precision_recall_curve(y[tr],score); f=2*pr[:-1]*re[:-1]/np.maximum(pr[:-1]+re[:-1],1e-12); valid=(re[:-1]>=floor)&(th>=0)
  if valid.any():
   j=np.argmax(np.where(valid,f,-1)); candidates.append((f[j],w,th[j],re[j]))
 if not candidates: continue
 vf,w,t,vr=max(candidates); s=np.where(gt,w*pt+(1-w)*qt,-1); tn,fp,fn,tp=confusion_matrix(y[te],s>=t).ravel(); row=dict(target=target,mode=mode,accuracy=(tn+tp)/len(te),recall=tp/(tp+fn),precision=tp/max(tp+fp,1),f1=2*tp/(2*tp+fp+fn),auc=roc_auc_score(y[te],s),val_f1=vf,val_recall=vr,weight=w,threshold=t,gate=pair[2],tn=tn,fp=fp,fn=fn,tp=tp); rows.append(row); print(row,flush=True); joblib.dump(dict(first=pair[0],second=pair[1],gate=pair[2],weight=w,threshold=t,cols=cols),out/f'{target}_{mode}.joblib'); pd.DataFrame(rows).to_csv(out/'metrics.csv',index=False)
