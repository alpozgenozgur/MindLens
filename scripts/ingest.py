from backend.config import Settings
from backend.corpus import Corpus
from backend.retrieval import Retriever


def main() -> None:
    settings = Settings()
    corpus = Corpus()
    retriever = Retriever(corpus, settings)
    retriever.ready(required=True)
    print(f"Indexed {len(corpus.chunks)} eligible passages in {settings.vector_path}")
    print(f"Embedding identity: {retriever.embedder.identity}")
    print(f"Corpus digest: {corpus.digest}")


if __name__ == "__main__":
    main()
