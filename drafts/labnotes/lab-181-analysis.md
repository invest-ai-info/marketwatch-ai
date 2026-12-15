# lab-181 分析メモ（今日の新しい方法・2026-12-16）

数字の出どころ＝method-lab.json batches['2026-12-16'] と method-lab-registry.json（スクリプトは固定の method_lab.py / research_rotation.py。この回で自分では計算していない）

```
{
 "id": "ml-5d88c31e",
 "name": "株価指数の5つで、「終値が200日移動平均より下」かつ「終値がその日の値幅の下から15%以内」かつ「月の25日以降」のときに買う",
 "spec": {
  "direction": "long",
  "universe": "index",
  "conds": [
   [
    "below_ma",
    200
   ],
   [
    "ibs_lt",
    0.15
   ],
   [
    "late_month"
   ]
  ],
  "exit": "hold_3"
 },
 "explore": {
  "n": 212,
  "mean": 0.2952,
  "lo": 0.1178,
  "hi": 0.4726,
  "win": 0.6415,
  "placebo": {
   "mean": 0.0268,
   "sd": 0.052,
   "p": 0.0005,
   "excess": 0.2684,
   "z": 5.164,
   "p_norm": 1.209668304608534e-07
  },
  "from": "1996-01-02"
 },
 "confirm": {
  "n": 81,
  "mean": 0.0793,
  "lo": -0.1788,
  "hi": 0.3374,
  "win": 0.4691,
  "placebo": {
   "mean": 0.0336,
   "sd": 0.0814,
   "p": 0.2854,
   "excess": 0.0458,
   "z": 0.562,
   "p_norm": 0.2870623205225781
  },
  "per_year": 9.0,
  "to": "2026-12-15",
  "halves": [
   {
    "from": "2018-01-01",
    "to": "2021-12-31",
    "n": 32,
    "mean": 0.0626,
    "excess": 0.0432
   },
   {
    "from": "2022-01-01",
    "to": "2026-12-15",
    "n": 49,
    "mean": 0.0903,
    "excess": 0.0608
   }
  ],
  "cost2_mean": 0.0711
 },
 "gates": {
  "explore": true,
  "eras": true,
  "instruments": true,
  "neighbors": true,
  "markets": true,
  "confirm": false,
  "cost": true,
  "frequency": false
 },
 "eras": [
  {
   "from": "1900-01-01",
   "to": "2007-12-31",
   "n": 85,
   "mean": 0.359,
   "excess": 0.3355
  },
  {
   "from": "2008-01-01",
   "to": "2012-12-31",
   "n": 92,
   "mean": 0.1202,
   "excess": 0.117
  },
  {
   "from": "2013-01-01",
   "to": "2017-12-31",
   "n": 35,
   "mean": 0.6003,
   "excess": 0.5469
  }
 ],
 "instruments": {
  "counted": 5,
  "positive": 4,
  "detail": [
   {
    "sym": "NKD=F",
    "n": 57,
    "excess": -0.0446
   },
   {
    "sym": "ES=F",
    "n": 64,
    "excess": 0.3536
   },
   {
    "sym": "NQ=F",
    "n": 53,
    "excess": 0.1989
   },
   {
    "sym": "YM=F",
    "n": 50,
    "excess": 0.2622
   },
   {
    "sym": "^FTSE",
    "n": 69,
    "excess": 0.2393
   }
  ]
 },
 "neighbors": {
  "counted": 3,
  "positive": 3
 },
 "others": {
  "n": 572,
  "mean": 0.1415,
  "excess": 0.1362,
  "markets": 8
 },
 "status": "near_miss"
}
```

counts: {"tried": 200, "pass_explore": 12, "pass_eras": 12, "pass_instruments": 12, "pass_neighbors": 12, "pass_markets": 11, "pass_confirm": 2, "pass_cost": 2, "pass_frequency": 0, "pass_all": 0, "duplicates": 0, "registered": 0, "by_source": {"idea": 0, "mutation": 19, "random": 181}}
