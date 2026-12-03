"""Offline ML benchmark. Synthetic smoke test by default; PhysioNet data stays local.
Not a clinical prediction system. Never load untrusted serialized models.
"""
import argparse
import json
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import roc_auc_score, average_precision_score, brier_score_loss, confusion_matrix

VITALS=["HR","O2Sat","Temp","SBP","Resp"]
def synthetic():
    rng=np.random.default_rng(42)
    for i in range(400):
        event=rng.random()<.3
        onset=int(rng.integers(14,26)) if event else 100
        t=np.arange(30)
        severity=np.clip((t-(onset-10))/10,0,1)
        base=np.array([82,98,36.8,122,16])+rng.normal(0,[8,1,.3,9,2])
        obs=base+severity[:,None]*np.array([32,-7,1.5,-26,9])+rng.normal(0,[6,1.5,.3,7,2],(30,5))
        obs[rng.random(obs.shape)<.08]=np.nan
        frame=pd.DataFrame(obs,columns=VITALS)
        # Fictional event label, six ticks ahead; unrelated to actual sepsis.
        frame["SepsisLabel"]=(t>=onset-6).astype(int)
        yield f"synthetic-{i}",frame

def physionet(root):
    paths=sorted(Path(root).rglob("*.psv"))
    if not paths:raise ValueError("No .psv files found")
    for p in paths:
        df=pd.read_csv(p,sep="|")
        if not set(VITALS+["SepsisLabel"]).issubset(df.columns):
            raise ValueError("Unexpected dataset schema: "+p.name)
        yield p.stem,df

def features(frame):
    raw=frame[VITALS].astype(float).replace([np.inf,-np.inf],np.nan)
    recent=raw.rolling(6,min_periods=1).mean()
    prior=raw.shift(1).rolling(6,min_periods=1).mean()
    return pd.concat([raw.add_suffix("_now"),recent.add_suffix("_mean6"),(raw-prior).add_suffix("_delta"),raw.isna().astype(float).add_suffix("_missing")],axis=1)

def benchmark(data,scope,models_dir=None):
    rows=[]; labels=[]; groups=[]; seen=set()
    for patient,frame in data:
        if patient in seen:raise ValueError("Duplicate patient identifier: "+patient)
        seen.add(patient)
        y=frame["SepsisLabel"]
        if not y.isin([0,1]).all():raise ValueError("Invalid label")
        x=features(frame)
        rows.append(x);labels.extend(y.astype(int));groups.extend([patient]*len(frame))
    X=pd.concat(rows,ignore_index=True);y=np.array(labels);g=np.array(groups)
    ids=np.array(sorted(seen))
    ever=np.array([y[g==i].max() for i in ids])
    train,test=train_test_split(ids,test_size=.2,random_state=42,stratify=ever)
    train,valid=train_test_split(train,test_size=.25,random_state=43,stratify=[ever[np.searchsorted(ids,i)] for i in train])
    assert not set(train)&set(test) and not set(train)&set(valid) and not set(valid)&set(test)
    tr,va,te=np.isin(g,train),np.isin(g,valid),np.isin(g,test)
    results={}
    for name,model in {
        "logistic":make_pipeline(SimpleImputer(strategy="median",add_indicator=True),StandardScaler(),LogisticRegression(max_iter=1000,random_state=42)),
        "hist_gradient_boosting":HistGradientBoostingClassifier(max_iter=100,max_depth=4,random_state=42)
    }.items():
        model.fit(X.loc[tr],y[tr])
        v=model.predict_proba(X.loc[va])[:,1]
        # Pick threshold on validation only: largest F1; test remains untouched.
        def f1(th):
            tn,fp,fn,tp=confusion_matrix(y[va],v>=th,labels=[0,1]).ravel()
            return 2*tp/max(1,2*tp+fp+fn)
        th=max(np.linspace(.05,.95,19),key=f1)
        p=model.predict_proba(X.loc[te])[:,1]
        tn,fp,fn,tp=confusion_matrix(y[te],p>=th,labels=[0,1]).ravel()
        if models_dir is not None:
            import joblib
            models_dir.mkdir(parents=True,exist_ok=True)
            joblib.dump(dict(model=model,features=list(X.columns),threshold=float(th),scope=scope,clinical_validation=False),models_dir/(name+".joblib"))
        results[name]={"AUROC":float(roc_auc_score(y[te],p)),"AUPRC":float(average_precision_score(y[te],p)),
                       "brier":float(brier_score_loss(y[te],p)),"threshold":float(th),
                       "sensitivity":float(tp/max(1,tp+fn)),"specificity":float(tn/max(1,tn+fp)),
                       "confusion":{"tn":int(tn),"fp":int(fp),"fn":int(fn),"tp":int(tp)}}
    return {"scope":scope,"clinical_validation":False,"patient_splits":{"train":len(train),"validation":len(valid),"test":len(test)},
            "test_rows":int(te.sum()),"test_prevalence":float(y[te].mean()),"metrics":results,
            "limitations":"Row-level metrics only; no official challenge utility, external validation, or deployment. Validation threshold selection is not probability calibration."}

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--data",type=Path,help="Approved locally extracted PhysioNet challenge PSV files")
    parser.add_argument("--out",type=Path,default=Path("research-results.json"))
    parser.add_argument("--models-dir",type=Path,help="Optional local trusted model artifact directory")
    args=parser.parse_args()
    data=physionet(args.data) if args.data else synthetic()
    scope="PhysioNet 2019 retrospective research; supplied shifted labels" if args.data else "Synthetic future-event smoke test; not sepsis or clinical evidence"
    report=benchmark(data,scope,args.models_dir)
    args.out.write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(report,indent=2))
