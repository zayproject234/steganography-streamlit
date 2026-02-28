# Daftar koefisien DCT (hasil kuantisasi, bisa positif/negatif)
koefisien_dct = [3, -2, 4, 5, -6, 2, -1]

# Langkah 1: Ambil nilai absolut (karena bit hanya dihitung dari nilai positif)
nilai_absolut = [abs(x) for x in koefisien_dct]

# Langkah 2: Ambil bit LSB dari masing-masing nilai
lsb = [x % 2 for x in nilai_absolut]

# Tampilkan hasil
print("Koefisien DCT:", koefisien_dct)
print("Nilai Absolut :", nilai_absolut)
print("Bit LSB       :", lsb)
