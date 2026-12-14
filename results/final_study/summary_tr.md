# Final benchmark — hızlı özet

## Deney tasarımı

- 36 sentetik problem örneği: n = 20, 50, 100, 150; kapasite oranı = 0.3, 0.5, 0.7; her kombinasyonda 3 örnek.
- Her sezgisel algoritma, her problemde seed 11, 22, 33 ile 1.000 aday değerlendirmesi yaptı. Toplam 324 koşu (algoritma başına 108).
- DP her problem örneğinde bir kez çalıştırıldı; 36 kesin optimum elde edildi. En büyük DP tablosu 165.496 hücreydi.
- Ağırlıklar [1,20], değerler [1,30] aralığından üretildi. Problem üretici seed'i 20261214.
- Son SA parametreleri: T0=10, geometric cooling=0.993, stopping temperature=1e-9. Böylece her run 1.000 evaluation yaptı.
- GA ayarları: population=40, crossover=0.8, mutation=1/n, tournament=3, elitism=1. Bu ayar, 18 pilot problemde ve beş seed'de test edilen üç yapılandırma arasında en düşük ortalama gap'i verdi.

## Genel sonuçlar

| Algoritma | Ortalama gap | Medyan gap | Optimum bulma oranı | Medyan süre | Ortalama bellek* |
|---|---:|---:|---:|---:|---:|
| Hill Climbing | %34.08 | %33.90 | %0.00 | 9.507 ms | 6.85 KiB |
| Simulated Annealing | %5.20 | %4.41 | %6.48 | 11.807 ms | 10.10 KiB |
| Genetic Algorithm | %12.08 | %12.17 | %10.19 | 14.943 ms | 74.80 KiB |
| Dynamic Programming | %0.00 | %0.00 | %100.00 | 2.819 ms | 1078.17 KiB |

* Bellek: Python `tracemalloc` ile ayrı tekrar; her problem ve algoritma için seed 11; sezgisellerde 36 örnek. RSS değildir. DP zamanı/memory değerleri aynı evaluation budget ile kıyaslanamaz; DP optimum referansıdır.

## Yorum

- SA en iyi genel solution quality: ortalama gap %5.20, ortalama kalite %94.80.
- GA optimum çözümü en sık buldu (%10.19; SA %6.48), ancak genel gap'i daha yüksek (%12.08).
- HC en hızlı ve en az bellek kullanan sezgisel; ama ortalama gap %34.08.
- Kapasite oranı arttığında üç heuristiğin gap'i düştü.
- Nesne sayısı büyüdükçe SA ve GA'nın gap'i yükseldi; özellikle GA'nın 150 item gap'i %23.72.
- Her algoritmanın döndürdüğü son çözüm kapasiteye uygundu. `infeasible_rate` yalnızca arama sırasında üretilen geçersiz adayların oranıdır.

## Dosyalar

- `raw_heuristic_runs.csv`: ham 324 koşu ve best-value history.
- `dynamic_programming_reference.csv`: 36 DP optimumu ve performans metrikleri.
- `comparison_by_size_and_capacity.csv`: boyut/kapasite bazında karşılaştırma.
- `instance_seed_summaries.csv`: her instance için seed özetleri.
- `convergence_checkpoints.csv`: her 50 evaluation'daki ilerleme.
- `ga_parameter_pilot_*.csv`: GA parametre pilotu.
- `plots/`: grafikler.
- `experimental_results_fr.md`: Hadil'in rapora entegre edebileceği Fransızca sonuç taslağı.

## Sınırlamalar

Deneyler sentetik veride, dört problem boyutunda, üç kapasite oranında, koşul başına üç instance ve heuristic başına üç seed ile yapıldı. GA pilotu üç parametre konfigürasyonunu karşılaştırdı; kapsamlı hiperparametre optimizasyonu değildir. Çalışma süresi Linux/Python 3.13.5 ortamından gelir; kullanıcının Windows makinesinde farklı olabilir.
