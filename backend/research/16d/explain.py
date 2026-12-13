import sys, pathlib, joblib, numpy as np, pandas as pd, shap
from sklearn.model_selection import train_test_split
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
root=pathlib.Path(sys.argv[2]); out=pathlib.Path(__file__).parent
D=pd.read_csv(sys.argv[1]); D['gender']=D.gender.map({'Male':1,'Female':0})
for c,l,h in [('height',1.2,2.2),('weight',25,250),('pulse_rate',30,220),('glucose',.1,60)]: D.loc[~D[c].between(l,h),c]=np.nan
D['bmi']=D.weight/D.height**2
base=['age','gender','height','weight','family_diabetes','family_hypertension','cardiovascular_disease','stroke']
def engineer(X):
 X=X.copy(); X['bmi']=X.weight/X.height**2; X['age_bmi']=X.age*X.bmi; X['age_fd']=X.age*X.family_diabetes; X['age_fh']=X.age*X.family_hypertension; X['bmi_gender']=X.bmi*X.gender; X['family_age']=X.age*X.family_hypertension
 if 'systolic_bp' in X:
  X['pulse_pressure']=X.systolic_bp-X.diastolic_bp; X['map']=(X.systolic_bp+2*X.diastolic_bp)/3; X['bmi_sbp']=X.bmi*X.systolic_bp
 return X
rows=[]; checks=[]; local=[]
for path in sorted((root/'phase16c').glob('*.joblib')):
 name=path.stem; a=joblib.load(path); y=D.diabetic.map({'Yes':1,'No':0}) if name.startswith('diabetic') else D.hypertensive.astype(int)
 tr,te=train_test_split(D.index,test_size=.2,stratify=y,random_state=42)
 cols=base+(['pulse_rate','glucose','systolic_bp','diastolic_bp'] if name.endswith('detailed') else [])
 def predict(z):
  X=engineer(pd.DataFrame(z,columns=cols)); return sum(w*m.predict_proba(X[c])[:,1] for (m,c),w in zip(a['models'],a['weights']))
 bg=D.loc[tr,cols].sample(24,random_state=42); sample=D.loc[te,cols].sample(64,random_state=42)
 ex=shap.Explainer(predict,bg,algorithm='permutation',seed=42); s=ex(sample,max_evals=2*len(cols)+1,silent=True)
 p=predict(sample); err=np.max(np.abs(s.base_values+s.values.sum(axis=1)-p)); checks.append(dict(model=name,n=len(sample),background=len(bg),max_additivity_error=err));
 for c,v in zip(cols,np.abs(s.values).mean(axis=0)): rows.append(dict(model=name,feature=c,mean_abs_shap=v))
 for i in range(len(sample)):
  for j,c in enumerate(cols):local.append(dict(model=name,example=i,feature=c,shap_value=s.values[i,j],base_score=s.base_values[i],score=p[i],flag=int(p[i]>=a['threshold'])))
 shap.plots.bar(s,show=False); plt.tight_layout(); plt.savefig(out/f'{name}_importance.png',dpi=140,bbox_inches='tight'); plt.close(); print(name,err,flush=True)
pd.DataFrame(rows).to_csv(out/'importance.csv',index=False);pd.DataFrame(checks).to_csv(out/'checks.csv',index=False);pd.DataFrame(local).to_csv(out/'local.csv',index=False)
