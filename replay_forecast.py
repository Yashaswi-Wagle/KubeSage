import pandas as pd
from xgboost import XGBRegressor
from scaler import pods_needed

df = pd.read_csv("data/run_20261228_1727.csv").iloc[12:-12].copy()

df["rps_prev"] = df["rps"].shift(1)
df["rps_prev2"] = df["rps"].shift(2)
df["rps_season"] = df["rps"].shift(18)
df["rps_future"] = df["rps"].shift(-6)
df = df.dropna()

split = int(len(df) * 0.8)
train = df.iloc[:split - 6]
test = df.iloc[split:].copy()

features = ["rps", "rps_prev", "rps_prev2", "rps_season"]
model = XGBRegressor(n_estimators=100, max_depth=3, learning_rate=0.1, random_state=42)
model.fit(train[features], train["rps_future"])

test["needed"] = test["rps_future"].apply(pods_needed)
test["now"] = test["rps"].apply(pods_needed)
test["forecast"] = pd.Series(model.predict(test[features]), index=test.index).apply(pods_needed)

print("test rows:", len(test))
for name in ["now", "forecast"]:
    short = (test[name] < test["needed"]).sum()
    extra = (test[name] > test["needed"]).sum()
    print(f"{name:8} too few: {short:3}   too many: {extra:3}")