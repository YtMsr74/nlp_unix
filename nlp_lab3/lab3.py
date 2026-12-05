from transformers import BertTokenizer, BertForMaskedLM
from torch.nn import functional as F
import torch

name = "DeepPavlov/rubert-base-cased"
tokenizer = BertTokenizer.from_pretrained(name)
model = BertForMaskedLM.from_pretrained(name, return_dict = True)
targets = {"частицы", "капли"}

text = "Под микроскопом видны маленькие круглые" + tokenizer.mask_token + " разных форм."
input = tokenizer._encode_plus(text, return_tensors = "pt")
mask_index = torch.where(input["input_ids"][0] == tokenizer.mask_token_id)
output = model(**input)

logits = output.logits
softmax = F.softmax(logits, dim = -1)
mask_word = softmax[0, mask_index[0], :]
top = torch.topk(mask_word, 10)
out = []
for token in top[-1][0].data:
    word = tokenizer.decode([token])
    out.append(word)
    print(word)

for i in targets:
    m = "попал" if i in out else "не попал"
    print(f"{i}: {m} в первую десятку")