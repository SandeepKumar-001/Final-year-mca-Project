from transformers import pipeline
import nltk
from nltk.tokenize import sent_tokenize

nltk.download('punkt')

# Load summarization model (CPU mode)
summarizer = pipeline(
    "summarization",
    model="facebook/bart-large-cnn",
    device=-1
)


def split_text(text, max_length=1000):
    sentences = sent_tokenize(text)
    chunks = []
    current_chunk = ""

    for sentence in sentences:
        if len(current_chunk) + len(sentence) < max_length:
            current_chunk += sentence + " "
        else:
            chunks.append(current_chunk)
            current_chunk = sentence + " "

    chunks.append(current_chunk)
    return chunks


def generate_summary(text, mode="bullet"):

    if mode == "bullet":
        instruction = """
        Create structured study notes in bullet points.
        Cover:
        - Definitions
        - Types
        - Important algorithms
        - Evaluation metrics
        - Applications
        """

    elif mode == "section":
        instruction = """
        Create section-wise academic notes with clear headings:
        Introduction
        Types of Machine Learning
        Key Components
        Applications
        Conclusion
        """

    elif mode == "revision":
        instruction = """
        Create a concise 1-page exam revision sheet.
        Only include high-value exam points.
        Be very concise.
        """

    else:
        instruction = "Summarize the following content clearly."

    chunks = split_text(text)
    summaries = []

    for chunk in chunks:
        prompt = instruction + "\n\n" + chunk
        result = summarizer(
            prompt,
            max_length=200,
            min_length=80,
            do_sample=False
        )
        summaries.append(result[0]['summary_text'])

    return "\n\n".join(summaries)

from transformers import AutoTokenizer, AutoModelForSeq2SeqLM
import random

# Load FLAN-T5 model
quiz_tokenizer = AutoTokenizer.from_pretrained("google/flan-t5-base")
quiz_model = AutoModelForSeq2SeqLM.from_pretrained("google/flan-t5-base")


def generate_question(text_chunk):

    prompt = f"""
    Generate ONE clear academic question based on the study material below.
    Do not use outside knowledge.

    Study material:
    {text_chunk}
    """

    inputs = quiz_tokenizer(
        prompt,
        return_tensors="pt",
        truncation=True,
        max_length=512
    )

    outputs = quiz_model.generate(
        **inputs,
        max_length=120,
        num_beams=4,
        early_stopping=True
    )

    return quiz_tokenizer.decode(outputs[0], skip_special_tokens=True)


def generate_answer(question, text_chunk):

    prompt = f"""
    Answer the question using ONLY the study material below.
    If the answer is not clearly present, say: Not found in text.

    Question:
    {question}

    Study material:
    {text_chunk}
    """

    inputs = quiz_tokenizer(
        prompt,
        return_tensors="pt",
        truncation=True,
        max_length=512
    )

    outputs = quiz_model.generate(
        **inputs,
        max_length=120,
        num_beams=4,
        early_stopping=True
    )

    return quiz_tokenizer.decode(outputs[0], skip_special_tokens=True)




import random

def generate_distractors(correct_answer, full_text):

    words = list(set(full_text.split()))

    # Clean short junk words
    words = [w for w in words if len(w) > 4]

    random.shuffle(words)

    distractors = []

    for word in words:
        if word.lower() not in correct_answer.lower():
            distractors.append(word)
        if len(distractors) == 3:
            break

    # If not enough, fallback
    while len(distractors) < 3:
        distractors.append("Alternative concept")

    return distractors