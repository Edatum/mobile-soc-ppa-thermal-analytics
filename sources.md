# Verified Public Sources — Mobile SoC PPA & Thermal Efficiency Dataset

Total verified SoCs: 26 commercially shipped mobile processors (2021-2025) across 5 vendors (Qualcomm, Apple, MediaTek, Samsung, Google).

## Primary Benchmark & Specification Sources (Per-SoC Audit Trail)

| Vendor | SoC | Process & Foundry | Primary Source URL |
| --- | --- | --- | --- |
| Apple | Apple A15 Bionic | TSMC 5 nanometers | https://nanoreview.net/en/soc/apple-a15-bionic |
| Apple | Apple A16 Bionic | TSMC 4 nanometers | https://nanoreview.net/en/soc/apple-a16-bionic |
| Apple | Apple A17 Pro | TSMC 3 nanometers | https://nanoreview.net/en/soc/apple-a17-pro |
| Apple | Apple A18 Pro | TSMC 3 nanometers | https://nanoreview.net/en/soc/apple-a18-pro |
| Apple | Apple A19 Pro | TSMC 3 nanometers | https://nanoreview.net/en/soc/apple-a19-pro |
| Google | Google Tensor G2 | Samsung 5 nanometers | https://nanoreview.net/en/soc/google-tensor-g2 |
| Google | Google Tensor G3 | Samsung 4 nanometers | https://nanoreview.net/en/soc/google-tensor-g3 |
| Google | Google Tensor G4 | Samsung 4 nanometers | https://nanoreview.net/en/soc/google-tensor-g4 |
| Google | Google Tensor G5 | TSMC 3 nanometers | https://nanoreview.net/en/soc/google-tensor-g5 |
| MediaTek | MediaTek Dimensity 9000 | TSMC 4 nanometers | https://nanoreview.net/en/soc/mediatek-dimensity-9000 |
| MediaTek | MediaTek Dimensity 9200 | TSMC 4 nanometers | https://nanoreview.net/en/soc/mediatek-dimensity-9200 |
| MediaTek | MediaTek Dimensity 9300 | TSMC 4 nanometers | https://nanoreview.net/en/soc/mediatek-dimensity-9300 |
| MediaTek | MediaTek Dimensity 9400 | TSMC 3 nanometers | https://nanoreview.net/en/soc/mediatek-dimensity-9400 |
| MediaTek | MediaTek Dimensity 9500 | TSMC 3 nanometers | https://nanoreview.net/en/soc/mediatek-dimensity-9500 |
| Qualcomm | Qualcomm Snapdragon 8 Gen 1 | Samsung 4 nanometers | https://nanoreview.net/en/soc/qualcomm-snapdragon-8-gen-1 |
| Qualcomm | Qualcomm Snapdragon 8 Gen 2 | TSMC 4 nanometers | https://nanoreview.net/en/soc/qualcomm-snapdragon-8-gen-2 |
| Qualcomm | Qualcomm Snapdragon 8 Gen 3 | TSMC 4 nanometers | https://nanoreview.net/en/soc/qualcomm-snapdragon-8-gen-3 |
| Qualcomm | Qualcomm Snapdragon 7 Plus Gen 3 | TSMC 4 nanometers | https://nanoreview.net/en/soc/qualcomm-snapdragon-7-plus-gen-3 |
| Qualcomm | Qualcomm Snapdragon 8s Gen 3 | TSMC 4 nanometers | https://nanoreview.net/en/soc/qualcomm-snapdragon-8s-gen-3 |
| Qualcomm | Qualcomm Snapdragon 8 Elite (Gen 4) | TSMC 3 nanometers | https://nanoreview.net/en/soc/qualcomm-snapdragon-8-gen-4 |
| Qualcomm | Qualcomm Snapdragon 8s Gen 4 | TSMC 4 nanometers | https://nanoreview.net/en/soc/qualcomm-snapdragon-8s-gen-4 |
| Qualcomm | Qualcomm Snapdragon 8 Gen 5 | TSMC 3 nanometers | https://nanoreview.net/en/soc/qualcomm-snapdragon-8-gen-5 |
| Qualcomm | Qualcomm Snapdragon 8 Elite Gen 5 | TSMC 3 nanometers | https://nanoreview.net/en/soc/qualcomm-snapdragon-8-elite-2 |
| Samsung | Samsung Exynos 2200 | Samsung 4 nanometers | https://nanoreview.net/en/soc/samsung-exynos-2200 |
| Samsung | Samsung Exynos 2400 | Samsung 4 nanometers | https://nanoreview.net/en/soc/samsung-exynos-2400 |
| Samsung | Samsung Exynos 2500 | Samsung 3 nanometers | https://nanoreview.net/en/soc/samsung-exynos-2500 |

## Supplementary Verified Power & Die Area Sources

- **Geekerwan CPU Multi-Core & Single-Core Peak Power (via Notebookcheck, Oct 2024):** https://www.notebookcheck.net/Snapdragon-8-Elite-fails-to-match-A18-Pro-in-CPU-efficiency-Dimensity-9400-lags-even-further-behind.906617.0.html (Apple A18 Pro ~12.0 W, Snapdragon 8 Elite ~16.5 W, Dimensity 9400 >18.0 W in Geekbench 6 Multi-Core).
- **Geekerwan GPU & Gaming Efficiency (via Notebookcheck, Oct 2024):** https://www.notebookcheck.net/Snapdragon-8-Elite-crushes-A18-Pro-in-GPU-performance-while-trading-blows-with-Dimensity-9400.906935.0.html (Honkai Impact 3 30-min session: Snapdragon 8 Elite 60 FPS @ 6.2 W, Dimensity 9400 60 FPS @ 6.0 W, Apple A18 Pro 51.2 FPS @ 5.5 W).
- **Apple A18 Pro Die Area (105 mm2):** https://wccftech.com/a18-pro-die-size-bigger-than-the-a17-pro-slc-cache-bigger-than-a18/ and https://en.wikipedia.org/wiki/Apple_A18.
- **Snapdragon 8 Elite Die Area (124.1 mm2):** https://en.namu.wiki/w/%ED%80%84%EC%BB%B4%20%EC%8A%A4%EB%83%85%EB%93%9C%EB%9E%98%EA%B3%A4/8%20%EC%8B%9C%EB%A6%AC%EC%A6%88/8%20Elite.
- **Unverified Rumor Audit (Excluded):** Dimensity 9400 150 mm2 die size rumor explicitly left blank (`NaN`) per https://www.itechguides.com/did-the-dimensity-9400-have-the-biggest-die-size-in-a-smartphone-chip/ because MediaTek never confirmed the figure.
