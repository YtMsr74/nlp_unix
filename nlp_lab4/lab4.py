import re
from transformers import AutoTokenizer, AutoModelForCausalLM

model_name = "ai-forever/rugpt3large_based_on_gpt2"
tokenizer = AutoTokenizer.from_pretrained(model_name)
model = AutoModelForCausalLM.from_pretrained(model_name, device_map="auto")

def generate(
    model, tok, text,
    do_sample=True, max_length=100, repetition_penalty=5.0,
    top_k=5, top_p=0.95, temperature=1,
    num_beams=1,
    no_repeat_ngram_size=3
    ):
  input_ids = tok.encode(text, return_tensors="pt")
  print(model.generate.__globals__['__file__'])
  out = model.generate(
      input_ids,
      max_length=max_length,
      repetition_penalty=repetition_penalty,
      do_sample=do_sample,
      top_k=top_k, top_p=top_p, temperature=temperature,
      num_beams=num_beams, no_repeat_ngram_size=no_repeat_ngram_size
      )
  return list(map(tok.decode, out))

text = "Тот, кто украшал данное здание явно был увлечён морской тематикой. Сначала осмотрим стены здания, после чего вернёмся к лицевой стороне." \
" На стене был изображен океан с его обитателями. Среди них можно был разглядеть косаток, которые играли вместе с"
results = generate(
    model, tokenizer, text,
    do_sample=False, max_length=150, repetition_penalty=1.5,
    top_k=70, top_p=0.95, temperature=0.6,
)
print(results[0])
print()

output = results[0].lower()
t1 = output.find("дельфинами")
t2 = output.find("фасад")
if (t1!=-1):
    print("Слово 'дельфинами' попало!")
else:
    print("Слово 'дельфинами' не попало")
if (t2!=-1):
    print("Слово 'фасад' попало!")
else:
    print("Слово 'фасад' не попало")
if (t1!=-1 and t2!=-1):
    if (t1 < t2):
        print("Правильный порядок!")
    else:
        print("Неправильный порядок")