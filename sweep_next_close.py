# same grid as sweep.py but the signal from day t's close is filled at day t+1's close

import os

from sweep import run_sweep

if __name__ == "__main__":
    os.makedirs("results", exist_ok=True)
    df = run_sweep(lag=2)
    df.to_csv("results/sweep_results_next_close.csv", index=False)
    print(f"\nWrote {len(df)} rows to results/sweep_results_next_close.csv")
