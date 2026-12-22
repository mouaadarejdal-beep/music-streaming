# Benchmarks — Music Streaming
- catalogue de 1,000 morceaux généré en 2 ms
- catalogue de 10,000 morceaux généré en 19 ms
- catalogue de 100,000 morceaux généré en 179 ms
- catalogue de 1,000,000 morceaux généré en 2,453 ms

## 1. Recherche par artiste (µs par recherche ; construction en ms)

| n | naïve | ABR aléatoire | hauteur | ABR trié | hauteur trié | construction ABR (ms) |
|---:|---:|---:|---:|---:|---:|---:|
| 1,000 | 41.490 | 0.392 | 10 | 1.127 | 50 | 0.374 |
| 10,000 | 419.815 | 0.522 | 18 | 7.900 | 500 | 5.835 |
| 100,000 | 4,170.390 | 0.675 | 29 | — | — | 85.140 |
| 1,000,000 | 59,095.700 | 1.437 | 41 | — | — | 1,450.758 |

## 2. Tri par titre (ms)

| n | tri_fusion | sorted (référence) |
|---:|---:|---:|
| 1,000 | 3.170 | 0.161 |
| 10,000 | 40.415 | 1.950 |
| 100,000 | 544.769 | 23.696 |
| 1,000,000 | 9,930.678 | 344.402 |

## 3. Top 10 des plus longs (ms)

| n | top_k (tas, O(n log k)) | tri_fusion complet |
|---:|---:|---:|
| 1,000 | 0.370 | 4.088 |
| 10,000 | 2.737 | 54.414 |
| 100,000 | 25.706 | 735.078 |
| 1,000,000 | 274.888 | 8,856.670 |

## 4. Recherche de 1 000 morceaux par id (ms)

| n | construction table | TableHachage | parcours de liste |
|---:|---:|---:|---:|
| 1,000 | 1.343 | 0.569 | 13.695 |
| 10,000 | 12.584 | 0.490 | 109.590 |
| 100,000 | 274.779 | 0.687 | 1,771.930 |

## 5. Playlist de 60 min : glouton contre DP

| candidats | glouton ms | glouton s | DP ms | DP s | DP pas=10 ms | DP pas=10 s |
|---:|---:|---:|---:|---:|---:|---:|
| 50 | 0.127 | 3597 | 14.756 | 3600 | 1.478 | 3591 |
| 200 | 0.671 | 3510 | 53.905 | 3600 | 4.951 | 3600 |
| 1000 | 4.197 | 3599 | 269.224 | 3600 | 23.929 | 3600 |
