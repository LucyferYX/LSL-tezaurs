import csv, sys

with open("lsl_vocab_priority.csv", encoding="utf-8") as f:
    reader = csv.reader(f)
    words = [row[0] for row in reader if row and row[0] != "word"]

with open("words_only.txt", "w", encoding="utf-8") as f:
    f.write("\n".join(words))

print(f"Extracted {len(words)} words to words_only.txt")
