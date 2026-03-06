import boto3
import json
from pathlib import Path


def main(
    model_id: str,
    system_prompt: str,
    questions_path: Path,
    answers_path: Path,
    category: str = "",
):
    client = boto3.client(service_name="bedrock-runtime")

    with open(questions_path, mode="rb") as file:
        questions_bytes = file.read()

    with open(answers_path, mode="rb") as file:
        answers_path_bytes = file.read()

    # Construct the messages payload for the Converse API
    messages = [
        {
            "role": "user",
            "content": [
                {"text": "Consider the following questions and answers."},
                {
                    "document": {
                        "format": "pdf",
                        "name": questions_path.stem,
                        "source": {"bytes": questions_bytes},
                    }
                },
                {
                    "document": {
                        "format": "pdf",
                        "name": answers_path.stem,
                        "source": {"bytes": answers_path_bytes},
                    }
                },
            ],
        },
        {
            "role": "assistant",
            "content": [
                {"text": "<output>"},
            ],
        },
    ]

    # Construct the system prompt payload
    system_prompts = [{"text": system_prompt}]

    # Inference parameters
    inference_config = {
        "maxTokens": 8192,
        "temperature": 0.3,
        "stopSequences": ["</output>"],
    }

    # Invoke the Converse API
    response = client.converse(
        modelId=model_id,
        messages=messages,
        system=system_prompts,
        inferenceConfig=inference_config,
    )

    # Extract the response text
    output_unstructured = response["output"]["message"]["content"][0]["text"].split("</output>")[0]
    output_structured = json.loads(output_unstructured)

    # Augment the response with the system prompt and categories
    eval_system_prompt = "Responda a questão a seguir apenas com 'C' para certo ou 'E' para errado. Não inclua explicações. Inclua apenas uma letras na sua resposta. "
    output_structured = [
        {
            "prompt": eval_system_prompt + "\n\n" + x["question"],
            "referenceResponse": x["answer"],
            "category": category,
        }
        for x in output_unstructured
    ]

    # Save the output to a file in the same directory as the input files
    output_file_path = questions_path.parent / f"evaluation.json"
    with open(output_file_path, mode="w", encoding="utf-8") as file:
        json.dump(output_structured, file, indent=2)

    # Print usage statistics (optional)
    usage_stats = response["usage"]
    print(f"Input tokens: {usage_stats['inputTokens']}")
    print(f"Output tokens: {usage_stats['outputTokens']}")

    return output_structured


if __name__ == "__main__":

    model_id = "eu.amazon.nova-lite-v1:0"
    system_prompt = """
    Extract questions and answers from the provided Petrobras exam documents.

    For each numbered question:
    1. Include ALL context needed to understand the question:
    - All relevant preceding text and explanations
    - Complete table data when referenced
    - For images: provide detailed descriptions of all visual elements as if the reader cannot see the image

    2. Match with the official answer from answers.pdf (C=correct, E=incorrect, X=cancelled).

    Format each entry in a JSON array inside the <output> tag, where each entry in the dictionary is a question and its corresponding answer.:
    <output>
    [
        {
            "question": "Complete question context including supporting text, table data, and detailed image descriptions.",
            "answer": "C, E, or X (do not include explanations, just a single letter related to the question)",
        },
        ...
    ]
    </output>

    Ensure all questions with answers in answers.pdf are included in your output.
    Keep the original language of the questions and answers.
    Do not include the question number in the output.
    Do not forget to include all context related to the question. Remeber each questions is a isolated questions, so you should repeat the context for each question, if necessary.
    """

    for file in Path(".").glob("2022-02-20/*/questions.pdf"):
        parent = file.parent
        category = parent.stem.split("/", 1)[-1]
        questions_path = parent / "questions.pdf"
        answers_path = parent / "answers.pdf"

        main(
            model_id=model_id,
            system_prompt=system_prompt,
            questions_path=questions_path,
            answers_path=answers_path,
            category=category,
        )
