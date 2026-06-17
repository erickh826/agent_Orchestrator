import os
from typing import Optional

class ProductRepoReader:
    """
    Reads files from the product repository.
    Ensures that all paths resolved are within the product repo.
    """
    def __init__(self, product_repo_path: str):
        self.product_repo_path = os.path.abspath(product_repo_path)
        
    def _resolve_path(self, relative_or_absolute_path: str) -> str:
        # If absolute and within repo, keep it. Otherwise, join with repo path.
        if os.path.isabs(relative_or_absolute_path):
            abs_path = os.path.abspath(relative_or_absolute_path)
        else:
            abs_path = os.path.abspath(os.path.join(self.product_repo_path, relative_or_absolute_path))
            
        if not abs_path.startswith(self.product_repo_path):
            raise ValueError(f"Path {abs_path} escapes the product repo root {self.product_repo_path}")
        return abs_path

    def read_file(self, file_path: str) -> Optional[str]:
        target_path = self._resolve_path(file_path)
        if not os.path.exists(target_path):
            return None
        with open(target_path, 'r', encoding='utf-8') as f:
            return f.read()

class ProductRepoWriter:
    """
    Writes files to the product repository.
    Used for emitting implementation results, reviews, and validation reports.
    """
    def __init__(self, product_repo_path: str):
        self.product_repo_path = os.path.abspath(product_repo_path)
        
    def _resolve_path(self, relative_or_absolute_path: str) -> str:
        if os.path.isabs(relative_or_absolute_path):
            abs_path = os.path.abspath(relative_or_absolute_path)
        else:
            abs_path = os.path.abspath(os.path.join(self.product_repo_path, relative_or_absolute_path))
            
        if not abs_path.startswith(self.product_repo_path):
            raise ValueError(f"Path {abs_path} escapes the product repo root {self.product_repo_path}")
        return abs_path

    def write_file(self, file_path: str, content: str) -> None:
        target_path = self._resolve_path(file_path)
        os.makedirs(os.path.dirname(target_path), exist_ok=True)
        with open(target_path, 'w', encoding='utf-8') as f:
            f.write(content)

    def append_file(self, file_path: str, content: str) -> None:
        target_path = self._resolve_path(file_path)
        os.makedirs(os.path.dirname(target_path), exist_ok=True)
        with open(target_path, 'a', encoding='utf-8') as f:
            f.write(content)
