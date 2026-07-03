import os
import yaml
from pathlib import Path
from research_and_analyst.logger import GLOBAL_LOGGER as log
from research_and_analyst.exception.custom_exception import ResearchAnalystException

def _project_root() -> Path:
    """
    Determine the absolute path of the project root directory.
    Example:
        /Users/abhia/automated-research-report-generation/research_and_analyst
    """
    return Path(__file__).resolve().parents[1]

data = {
    "name": "Abhishek",
    "role": "AI Engineer"
}

print(yaml.dump(data))

print (os.getcwd())

def load_config(config_path: str | None = None) -> dict:

    """
        Load YAML configuration from a consistent project-level location.

        🔹 Priority:
            1. Explicit `config_path` argument (if provided)
            2. CONFIG_PATH environment variable
            3. Default path: <project_root>/config/configuration.yaml

        Args:
            config_path (str | None): Optional explicit config file path.

        Returns:
            dict: Parsed configuration dictionary.

        Raises:
            ResearchAnalystException: If config file missing or invalid.
        """
    try: 
        env_path= os.getenv("CONFIG_PATH")
        if config_path is None:
            config_path= env_path or str(_project_root()/"config"/"configuration.yaml")

        path=Path(config_path)

        if not path.is_absolute():
            path= _project_root()/path

        if not path.exists():
            log.error("Configuration file not found", path=str(path))

        with open(path, "r", encoding="utf-8") as f:
            config= yaml.safe_load(f) or {}


        top_keys= list(config.keys()) if isinstance(config, dict) else []
        log.info("configuration loaded succesfully", path=str(path), keys=top_keys)
        return config


   
    except Exception as e:
        log.error("Error in loading configutaion", error=str(e))
        raise ResearchAnalystException("Failed to load configuration file", e)




if __name__== "__main__":
    print(__file__)

# python -m research_and_analyst.utils.config_loader
