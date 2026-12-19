from pathlib import Path
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT / ".env", extra="ignore")
    agent_provider: Literal["mock", "agentarts"] = "agentarts"
    mock_scenario: Literal["normal", "failed"] = "normal"
    mock_delay_ms: int = Field(default=250, ge=0)
    agentarts_invoke_url: str = ""
    agentarts_api_key: str = Field(default="", repr=False)
    agentarts_timeout_sec: int = Field(default=180, gt=0)
    preparation_provider: Literal["mock", "agentarts"] = "agentarts"
    preparation_academic_url: str = ""
    preparation_academic_key: str = Field(default="", repr=False)
    preparation_life_community_url: str = ""
    preparation_life_community_key: str = Field(default="", repr=False)
    preparation_communication_url: str = ""
    preparation_communication_key: str = Field(default="", repr=False)
    preparation_reasoning_url: str = ""
    preparation_reasoning_key: str = Field(default="", repr=False)
    preparation_arts_url: str = ""
    preparation_arts_key: str = Field(default="", repr=False)
    preparation_aac_url: str = ""
    preparation_aac_key: str = Field(default="", repr=False)
    student_materials_url: str = ""
    student_materials_key: str = Field(default="", repr=False)

    @property
    def student_materials_configured(self) -> bool:
        return bool(self.student_materials_url.strip() and self.student_materials_key.strip())

    def preparation_target(self, domain: str) -> tuple[str, str]:
        if domain not in {"academic", "life_community", "communication", "reasoning", "arts", "aac"}:
            raise ValueError("未知备课领域")
        return getattr(self, f"preparation_{domain}_url"), getattr(self, f"preparation_{domain}_key")

    def preparation_configured(self, domain: str) -> bool:
        if self.preparation_provider == "mock":
            return True
        url, key = self.preparation_target(domain)
        return bool(url and key)

    @property
    def configured(self) -> bool:
        return self.agent_provider == "mock" or bool(self.agentarts_invoke_url and self.agentarts_api_key)
