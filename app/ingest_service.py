from pinecone import Pinecone
from dotenv import load_dotenv
import os

load_dotenv()

pc = Pinecone(
    api_key=os.getenv("PINECONE_API_KEY")
)

index = pc.Index(
    os.getenv("PINECONE_INDEX")
)


def ingest_chunks(chunks, filename):

    records = []

    for i, chunk in enumerate(chunks):

        records.append(
            {
                "_id": f"{filename}_chunk_{i}",
                "text": chunk
            }
        )

    BATCH_SIZE = 96

    for i in range(0, len(records), BATCH_SIZE):

        batch = records[i:i+BATCH_SIZE]

        index.upsert_records(
            namespace="default",
            records=batch
        )