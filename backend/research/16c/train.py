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
rows=[]; curves=[]; selection=[]
def transform(m,p):
 if m is None:return p
 if isinstance(m,LogisticRegression):return m.predict_proba(p.reshape(-1,1))[:,1]
 return m.predict(p)
def fit_cal(method,p,y):
 if method=='sigmoid':return LogisticRegression(C=1e6).fit(p.reshape(-1,1),y)
 if method=='isotonic':return IsotonicRegression(out_of_bounds='clip').fit(p,y)
 return None
for name,path in paths.items():
 a=joblib.load(root/path); y=D.diabetic.map({'Yes':1,'No':0}) if name.startswith('diabetic') else D.hypertensive.astype(int)
 tr,te=train_test_split(D.index,test_size=.2,stratify=y,random_state=42); cv=StratifiedKFold(3,shuffle=True,random_state=42)
 p=sum(w*cross_val_predict(clone(m),D.loc[tr,c],y.loc[tr],cv=cv,method='predict_proba')[:,1] for (m,c),w in zip(a['models'],a['weights']))
 q=sum(w*m.predict_proba(D.loc[te,c])[:,1] for (m,c),w in zip(a['models'],a['weights']))
 yt=y.loc[tr].to_numpy(); ye=y.loc[te].to_numpy(); pred=q>=a['threshold']; scores={}; calibrators={}
 for method in ['original','sigmoid','isotonic']:
  v=np.empty(len(p))
  for i,j in cv.split(p,yt):v[j]=transform(fit_cal(method,p[i],yt[i]),p[j])
  scores[method]=brier_score_loss(yt,v)
  m=fit_cal(method,p,yt); calibrators[method]=m; r=transform(m,q)
  rows.append(dict(model=name,method=method,cv_brier=scores[method],brier=brier_score_loss(ye,r),log_loss=log_loss(ye,r),auc=roc_auc_score(ye,r),accuracy=accuracy_score(ye,pred),recall=recall_score(ye,pred),precision=precision_score(ye,pred),f1=f1_score(ye,pred)))
  obs,avg=calibration_curve(ye,r,n_bins=8,strategy='quantile')
  curves.extend(dict(model=name,method=method,mean_probability=x,observed_fraction=z) for x,z in zip(avg,obs))
 best=min(scores,key=scores.get); selection.append(dict(model=name,method=best)); joblib.dump(dict(**a,calibrator=calibrators[best],calibration_method=best),out/f'{name}.joblib'); print(name,best,flush=True)
pd.DataFrame(rows).to_csv(out/'metrics.csv',index=False);pd.DataFrame(curves).to_csv(out/'curves.csv',index=False);pd.DataFrame(selection).to_csv(out/'selection.csv',index=False)
