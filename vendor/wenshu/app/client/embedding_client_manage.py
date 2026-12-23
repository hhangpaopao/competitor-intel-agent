import os

from langchain_openai import OpenAIEmbeddings


from app.conf.app_config import EmbeddingConfig, app_config


class EmbeddingClientManager:
    def __init__(self,config):
        self.client :OpenAIEmbeddings|None= None
        self.config:EmbeddingConfig = config
    def _get_url(self):
        base = os.environ.get("EMBEDDING_BASE_URL")
        return base if base else f"http://{self.config.host}:{self.config.port}"

    def _get_model(self):
        return os.environ.get("EMBEDDING_MODEL", self.config.model)

    def _get_key(self):
        return os.environ.get("EMBEDDING_API_KEY", "unused")

    def init(self):
        self.client=OpenAIEmbeddings( model=self._get_model(),base_url=self._get_url(),api_key=self._get_key(),check_embedding_ctx_length=False, )
embedding_client_manager = EmbeddingClientManager(app_config.embedding)

if __name__ == "__main__":
    embedding_client_manager.init()
    embeddings = embedding_client_manager.client
    text = "What is deep learning?"

    query_result = embeddings.embed_query(text)
    print(query_result[:3])