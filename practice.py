import pandas as pd
from xgboost import XGBRegressor

df = pd.read_csv("data/run_20261228_1727.csv")

df["rps_prev"] = df["rps"].shift(1)
df["rps_prev2"] = df["rps"].shift(2)
df["rps_future"] = df["rps"].shift(-6)
df["rps_season"] = df["rps"].shift(18)
df["rps_avg"] = df["rps"].rolling(6).mean()
df = df.dropna()

columns = df[["rps","rps_prev","rps_prev2","rps_future","rps_season"]]
split = int(len(df)*0.8)
train = df.iloc[:split]
test = df.iloc[split:]

print(columns.head(5))
print(len(df))
print("total:", len(df))
print("train:", len(train))
print("test:", len(test))

#baseline prediction

prediction = test["rps"]
actual = test["rps_future"]

error = (actual - prediction).abs()
print("persistence MAE:", error.mean())


prediction = test["rps_season"]
actual = test["rps_future"]

error = (actual - prediction).abs()
print("seasonal MAE:", error.mean())

features = ["rps","rps_prev","rps_prev2","rps_season"]

model = XGBRegressor(n_estimators = 100, max_depth = 3, random_state=42, learning_rate = 0.1)
model.fit(train[features],train["rps_future"])
prediction = model.predict(test[features])

actual = test["rps_future"]
mae = (prediction - actual).abs().mean()

print("XGBoost MAE: ",mae)

predict = test["rps_avg"]
actual = test["rps_future"]
print("moving average MAE:", (actual - predict).abs().mean())