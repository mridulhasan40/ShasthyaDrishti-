import sys, pathlib, numpy as np,pandas as pd,optuna,joblib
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
optuna.logging.set_verbosity(optuna.logging.WARNING)
for target,mode,floor in [('diabetic','quick',.45),('diabetic','detailed',.8),('hypertensive','quick',.6),('hypertensive','detailed',.7)]:
 y=D[target].map({'Yes':1,'No':0}) if target=='diabetic' else D[target].astype(int)
 tr,te=train_test_split(D.index,test_size=.2,stratify=y,random_state=42)
 cols=base+(['glucose','pulse_rate','systolic_bp','diastolic_bp','pulse_pressure','map'] if mode=='detailed' else [])+['age_bmi']; X=D[cols]; cv=StratifiedKFold(3,shuffle=True,random_state=42)
 def build(t):
  if t.suggest_categorical('model',['LR','GB'])=='LR': m=LogisticRegression(C=t.suggest_float('C',.001,10,log=True),class_weight={0:1,1:t.suggest_float('weight',1,6)},max_iter=1000)
  else: m=GradientBoostingClassifier(n_estimators=t.suggest_int('trees',30,90),max_depth=t.suggest_int('depth',1,3),learning_rate=t.suggest_float('lr',.02,.2,log=True),min_samples_leaf=t.suggest_int('leaf',5,40),random_state=42)
  return make_pipeline(SimpleImputer(strategy='median'),StandardScaler(),m)
 def objective(t):
  p=cross_val_predict(build(t),X.loc[tr],y.loc[tr],cv=cv,method='predict_proba')[:,1]; pr,re,th=precision_recall_curve(y.loc[tr],p); f=2*pr[:-1]*re[:-1]/np.maximum(pr[:-1]+re[:-1],1e-12); j=np.argmax(np.where(re[:-1]>=floor,f,-1)); t.set_user_attr('threshold',float(th[j])); t.set_user_attr('recall',float(re[j])); return float(f[j])
 s=optuna.create_study(direction='maximize',sampler=optuna.samplers.TPESampler(seed=42,n_startup_trials=4)); s.optimize(objective,n_trials=10); b=s.best_trial; m=build(optuna.trial.FixedTrial(b.params)); m.fit(X.loc[tr],y.loc[tr]); p=m.predict_proba(X.loc[te])[:,1]; t=b.user_attrs['threshold']; tn,fp,fn,tp=confusion_matrix(y.loc[te],p>=t).ravel(); row=dict(target=target,mode=mode,accuracy=(tn+tp)/len(te),recall=tp/(tp+fn),precision=tp/max(tp+fp,1),f1=2*tp/(2*tp+fp+fn),auc=roc_auc_score(y.loc[te],p),val_f1=b.value,val_recall=b.user_attrs['recall'],threshold=t,tn=tn,fp=fp,fn=fn,tp=tp,params=str(b.params)); rows.append(row); print(row,flush=True); joblib.dump(dict(model=m,cols=cols,threshold=t),out/f'{target}_{mode}.joblib'); s.trials_dataframe().to_csv(out/f'{target}_{mode}_trials.csv',index=False); pd.DataFrame(rows).to_csv(out/'metrics.csv',index=False)
