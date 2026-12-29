import pandas as pd

df = pd.read_csv("data/run_20261229_0952.csv")
df = df.iloc[12:-12].copy()   # remove first and last 60 seconds

mean = df["p95_seconds"].mean()
std = df["p95_seconds"].std()

df["z"] = (df["p95_seconds"] - mean) / std   # how unusual each row is

unusual = df[df["z"] > 3]

print("average p95:", mean)
print("standard deviation:", std)
print("unusual rows:", len(unusual))
print(unusual[["time", "rps", "p95_seconds", "pods", "z"]].to_string(index=False))

from sklearn.ensemble import IsolationForest

features = ["rps", "p95_seconds", "cpu_cores"]
df["cpu_cores"] = df["cpu_cores"].ffill()   # fill any gap with the previous value

forest = IsolationForest(contamination=0.03, random_state=42)
df["forest"] = forest.fit_predict(df[features])   # -1 means unusual

odd = df[df["forest"] == -1]
print("isolation forest rows:", len(odd))
print(odd[["time", "rps", "p95_seconds", "cpu_cores", "z"]].to_string(index=False))
