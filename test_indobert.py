from transformers import pipeline

classifier = pipeline(
    "sentiment-analysis",
    model="w11wo/indonesian-roberta-base-sentiment-classifier"
)

text = "Hari ini saya sangat senang"

result = classifier(text)

print(result)