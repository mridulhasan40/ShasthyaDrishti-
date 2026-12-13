import sys, pathlib, joblib, numpy as np, pandas as pd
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
from sklearn.metrics import confusion_matrix
rows=[]
for path in sorted((root/'phase16c').glob('*.joblib')):
 name=path.stem; a=joblib.load(path); y=D.diabetic.map({'Yes':1,'No':0}) if name.startswith('diabetic') else D.hypertensive.astype(int)
 tr,te=train_test_split(D.index,test_size=.2,stratify=y,random_state=42)
 X=engineer(D.loc[te]); p=sum(w*m.predict_proba(X[c])[:,1] for (m,c),w in zip(a['models'],a['weights'])); pred=p>=a['threshold']; yy=y.loc[te].to_numpy()
 groups={'overall':np.repeat('all',len(X)), 'gender':X.gender.map({0:'Female',1:'Male'}).to_numpy(), 'age':pd.cut(X.age,[-np.inf,39,59,np.inf],labels=['under 40','40-59','60+']).astype(str).to_numpy()}
 for kind,g in groups.items():
  for label in np.unique(g):
   mask=g==label; tn,fp,fn,tp=confusion_matrix(yy[mask],pred[mask],labels=[0,1]).ravel(); div=lambda a,b:a/b if b else np.nan
   rows.append(dict(model=name,group=kind,label=label,n=mask.sum(),positives=tp+fn,tn=tn,fp=fp,fn=fn,tp=tp,accuracy=div(tp+tn,mask.sum()),recall=div(tp,tp+fn),precision=div(tp,tp+fp),f1=div(2*tp,2*tp+fp+fn),fpr=div(fp,fp+tn)))
r=pd.DataFrame(rows);r.to_csv(out/'fairness.csv',index=False); print(r[['model','label','n','positives','accuracy','recall','precision','f1','fpr']].round(3).to_string(index=False))
