import pandas as pd
from xgboost import XGBRegressor

df = pd.read_csv("data/run_20261229_0952.csv")
df = df.iloc[12:-12]   # remove first and last 60 seconds

df["rps_prev"] = df["rps"].shift(1)
df["rps_prev2"] = df["rps"].shift(2)
df["rps_future"] = df["rps"].shift(-6)
season_shift = 18  # bursty: 12, periodic: 18
df["rps_season"] = df["rps"].shift(season_shift)
df["rps_avg"] = df["rps"].rolling(6).mean()
df = df.dropna()

columns = df[["rps", "rps_prev", "rps_prev2", "rps_future", "rps_season"]]
split = int(len(df) * 0.8)
train = df.iloc[:split - 6]   # 6-row gap so training never sees test answers
test = df.iloc[split:]

print(columns.head(5))
print("total:", len(df))
print("train:", len(train))
print("test:", len(test))

# baseline predictions
actual = test["rps_future"]

prediction = test["rps"]
print("persistence MAE:", (actual - prediction).abs().mean())

prediction = test["rps_season"]
print("seasonal MAE:", (actual - prediction).abs().mean())

# XGBoost
features = ["rps", "rps_prev", "rps_prev2", "rps_season"]

model = XGBRegressor(n_estimators=100, max_depth=3, random_state=42, learning_rate=0.1)
model.fit(train[features], train["rps_future"])
prediction = model.predict(test[features])
print("XGBoost MAE:", (actual - prediction).abs().mean())

# moving average
prediction = test["rps_avg"]
print("moving average MAE:", (actual - prediction).abs().mean())