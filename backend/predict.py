from pathlib import Path
from functools import lru_cache
import numpy as np
import pandas as pd
import joblib
ROOT = Path(__file__).resolve().parent
BASE = ['age','gender','height','weight','family_diabetes','family_hypertension','cardiovascular_disease','stroke']
CLINICAL = ['pulse_rate','glucose','systolic_bp','diastolic_bp']
LABEL = {'age':'Age','height':'Height (m)','weight':'Weight (kg)','pulse_rate':'Pulse rate','glucose':'Blood glucose (mmol/L)','systolic_bp':'Upper blood pressure','diastolic_bp':'Lower blood pressure'}

def engineer(X):
    X = X.copy()
    X['bmi'] = X.weight / X.height**2
    X['age_bmi'] = X.age * X.bmi
    X['age_fd'] = X.age * X.family_diabetes
    X['age_fh'] = X.age * X.family_hypertension
    X['bmi_gender'] = X.bmi * X.gender
    X['family_age'] = X.age * X.family_hypertension
    if 'systolic_bp' in X:
        X['pulse_pressure'] = X.systolic_bp - X.diastolic_bp
        X['map'] = (X.systolic_bp + 2*X.diastolic_bp)/3
        X['bmi_sbp'] = X.bmi * X.systolic_bp
    return X

@lru_cache(maxsize=4)
def load(name):
    if name not in [f'{d}_{m}' for d in ('diabetic','hypertensive') for m in ('quick','detailed')]:
        raise ValueError('Unknown model')
    return joblib.load(ROOT/'models'/f'{name}.joblib')

def score(name, X):
    a = load(name)
    X = engineer(X)
    p = sum(w*m.predict_proba(X[c])[:,1] for (m,c),w in zip(a['models'],a['weights']))
    return p, p >= a['threshold']

def predict(patient, disease='diabetic', mode='quick'):
    name = f'{disease}_{mode}'
    a = load(name)
    cols = BASE + (CLINICAL if mode == 'detailed' else [])
    if set(patient) != set(cols):
        raise ValueError(f'Expected exactly these fields: {cols}')
    x = dict(patient)
    x['gender'] = {'Male':1,'Female':0}.get(x['gender'],x['gender'])
    if x['gender'] not in (0,1) or isinstance(x['gender'],str): raise ValueError('gender must be binary')
    for c in cols:
        try: x[c] = float(x[c])
        except (TypeError, ValueError): raise ValueError(f'{c} must be a number') from None
        if not np.isfinite(x[c]): raise ValueError(f'Invalid {c}')
    for c in ['gender','family_diabetes','family_hypertension','cardiovascular_disease','stroke']:
        if x[c] not in (0,1): raise ValueError(f'{c} must be binary')
    limits = {'age':(21,80),'height':(1.2,2.2),'weight':(25,250),'pulse_rate':(30,220),'glucose':(.1,60),'systolic_bp':(1,300),'diastolic_bp':(1,200)}
    for c,(lo,hi) in limits.items():
        if c in x and not lo <= x[c] <= hi: raise ValueError(f'{LABEL[c]} must be between {lo:g} and {hi:g}.')
    if mode=='detailed' and x['systolic_bp'] <= x['diastolic_bp']: raise ValueError('The upper blood pressure number must be higher than the lower number.')
    p, flag = score(name,pd.DataFrame([x]))
    return {'model':name,'screening_flag':bool(flag[0]),'research_only':True,'message':'Screening result, not a diagnosis.'}
