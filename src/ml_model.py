"""
ml_model.py
Trains, evaluates, and saves the LightGBM forecasting model.
"""

import pandas as pd
import numpy as np
import pickle
import json
import os
import lightgbm as lgb
from sklearn.metrics import mean_absolute_error, mean_squared_error
from sklearn.model_selection import TimeSeriesSplit


LGBM_PARAMS = {
    'objective':         'regression',
    'metric':            'mae',
    'learning_rate':     0.05,
    'num_leaves':        63,
    'max_depth':         -1,
    'min_child_samples': 20,
    'feature_fraction':  0.8,
    'bagging_fraction':  0.8,
    'bagging_freq':      5,
    'reg_alpha':         0.1,
    'reg_lambda':        0.1,
    'n_estimators':      500,
    'random_state':      42,
    'verbose':           -1,
}


def mape(actual, pred):
    return np.mean(np.abs((actual - pred) / (actual + 1e-5))) * 100


def train(X_train, y_train, X_val=None, y_val=None, params=None):
    p = params or LGBM_PARAMS
    model = lgb.LGBMRegressor(**p)

    if X_val is not None:
        model.fit(
            X_train, y_train,
            eval_set=[(X_val, y_val)],
            callbacks=[lgb.early_stopping(50, verbose=False),
                       lgb.log_evaluation(100)]
        )
    else:
        model.fit(X_train, y_train)

    return model


def predict(model, X):
    preds = model.predict(X)
    return np.maximum(preds, 0)


def evaluate(model, X_test, y_test):
    preds = predict(model, X_test)
    mae_  = mean_absolute_error(y_test, preds)
    rmse_ = np.sqrt(mean_squared_error(y_test, preds))
    mape_ = mape(y_test.values, preds)

    print(f"  MAE      : {mae_:.2f}")
    print(f"  RMSE     : {rmse_:.2f}")
    print(f"  MAPE     : {mape_:.2f}%")
    print(f"  Accuracy : {100 - mape_:.2f}%")

    return {'mae': mae_, 'rmse': rmse_, 'mape': mape_, 'accuracy': 100 - mape_}


def cross_validate(df, features, target, n_splits=5, params=None):
    X = df[features]
    y = df[target]
    tscv = TimeSeriesSplit(n_splits=n_splits)
    scores = []

    for fold, (train_idx, val_idx) in enumerate(tscv.split(X)):
        X_tr, X_val = X.iloc[train_idx], X.iloc[val_idx]
        y_tr, y_val = y.iloc[train_idx], y.iloc[val_idx]

        m     = train(X_tr, y_tr, params=params)
        preds = predict(m, X_val)
        mae_  = mean_absolute_error(y_val, preds)
        mape_ = mape(y_val.values, preds)

        scores.append({'fold': fold+1, 'mae': mae_, 'mape': mape_})
        print(f"  Fold {fold+1} → MAE: {mae_:.2f}  MAPE: {mape_:.2f}%")

    cv_df = pd.DataFrame(scores)
    print(f"\n  CV Mean MAE  : {cv_df['mae'].mean():.2f} ± {cv_df['mae'].std():.2f}")
    print(f"  CV Mean MAPE : {cv_df['mape'].mean():.2f}% ± {cv_df['mape'].std():.2f}%")
    return cv_df


def save_model(model, features, metrics, path="../models"):
    os.makedirs(path, exist_ok=True)
    with open(f"{path}/lgbm_model.pkl", 'wb') as f:
        pickle.dump(model, f)

    metadata = {
        'model':    'LightGBM',
        'features': features,
        'metrics':  metrics,
        'params':   LGBM_PARAMS,
    }
    with open(f"{path}/model_metadata.json", 'w') as f:
        json.dump(metadata, f, indent=2)

    print(f"✅ Model saved → {path}/lgbm_model.pkl")


def load_model(path="../models/lgbm_model.pkl"):
    with open(path, 'rb') as f:
        return pickle.load(f)


def get_feature_importance(model, features):
    return pd.DataFrame({
        'feature':    features,
        'importance': model.feature_importances_
    }).sort_values('importance', ascending=False)


if __name__ == "__main__":
    import sys
    sys.path.append('..')

    df = pd.read_csv('../data/processed/features.csv', parse_dates=['date'])
    with open('../data/processed/feature_list.json') as f:
        config = json.load(f)

    FEATURES = config['features']
    TARGET   = config['target']
    SPLIT    = '2024-10-01'

    train_df = df[df['date'] < SPLIT]
    test_df  = df[df['date'] >= SPLIT]

    X_train, y_train = train_df[FEATURES], train_df[TARGET]
    X_test,  y_test  = test_df[FEATURES],  test_df[TARGET]

    print("Training LightGBM...")
    model = train(X_train, y_train, X_test, y_test)

    print("\nTest Set Evaluation:")
    metrics = evaluate(model, X_test, y_test)

    print("\nCross Validation:")
    cross_validate(df, FEATURES, TARGET)

    save_model(model, FEATURES, metrics)

    print("\nTop 10 Features:")
    print(get_feature_importance(model, FEATURES).head(10).to_string(index=False))
