# Wetland-Methane-GeoAI

[Explore sites and monthly predictions](https://mikegeoai.com/wetland/) · [Site scores](docs/scores.csv) · [Predictions](docs/predictions.csv)

Can meteorology improve monthly methane flux estimates at a wetland without training observations nearby?

Across 31 wetlands and 1,367 site-months (2006–2018), the calendar-month median had the lowest site-averaged absolute error. Results vary by site.

| Method | Mean site MAE (nmol CH₄ m⁻² s⁻¹) | Sites improving on median |
| --- | ---: | ---: |
| Calendar-month median | 50.96 | — |
| Random forest | 57.35 | 14 |
| XGBoost | 53.47 | 12 |

## Design

- Match daily records to WET metadata by normalized site ID. Five metadata IDs lacked exact matches (US-MAC, US-StJ, US-Tw1, US-Tw4, US-Tw5). Retain complete days and average months with at least 25 such days. Coverage differs among towers.
- Estimate the historical, gap-filled tower flux FCH4_F_ANNOPTLM from monthly averages of air temperature, vapor pressure deficit and daily precipitation, plus latitude and cyclic month. No satellite imagery is used.
- Hold out each tower and exclude all training locations within 100 km for all dates. Recompute the seasonal median from training rows only. Compare predictions using equal weight per site. Bias is prediction minus reference.
- Paired bootstrap intervals resample sites 5,000 times. Shared training sets and spatial dependence limit interpretation. Both model differences include zero in their 95% intervals. Gap filling may introduce weather dependence in the target. These results measure spatial transfer within this sample. They do not establish future forecasting performance or map regional emissions.

## Reproduce

Use Python 3.12 in a clean virtual environment. The first run downloads checksum-verified public files into data/. The dashboard works from committed outputs without retraining.

```sh
python -m pip install -r requirements.txt
python benchmark.py
python -m unittest discover -s tests -v
python -m http.server 8000 --directory docs
```

Visit http://localhost:8000/. Optionally run `python land.py` to rebuild the bundled coastline.

## Attribution

Thanks to the contributing tower teams and [Delwiche et al. (2021), FLUXNET-CH₄](https://essd.copernicus.org/articles/13/3607/2021/). Data accessed via [X-MethaneWet, ymsun99, pinned snapshot](https://huggingface.co/datasets/ymsun99/X-MethaneWet/tree/c445a98ffb0a99407cf7db7ca234901ae2e8cc98/FLUXNET-CH4) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The derived tables filter sites, aggregate daily observations and add predictions and errors. Site IDs preserve attribution back to the source metadata. Land outlines adapted from [Natural Earth](https://www.naturalearthdata.com/) 1:110m public domain data.
