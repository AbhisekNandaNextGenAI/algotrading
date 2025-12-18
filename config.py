import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

class Config:
    BLOFIN_API_KEY = os.getenv("BLOFIN_API_KEY")
    BLOFIN_API_SECRET = os.getenv("BLOFIN_API_SECRET")
    BLOFIN_PASSPHRASE = os.getenv("BLOFIN_PASSPHRASE")
    
    # Validation
    @classmethod
    def validate(cls):
        missing = []
        if not cls.BLOFIN_API_KEY: missing.append("BLOFIN_API_KEY")
        if not cls.BLOFIN_API_SECRET: missing.append("BLOFIN_API_SECRET")
        if not cls.BLOFIN_PASSPHRASE: missing.append("BLOFIN_PASSPHRASE")
        
        if missing:
            print(f"WARNING: Missing environment variables: {', '.join(missing)}")
            print("System will run in SIMULATION/VIEW-ONLY mode. Live trading will fail if attempted.")
            return False
        return True

# Optional: Set default trading parameters here
GRID_LEVELS = 10
GRID_BS_AMT = 0.001 # Base currency amount per grid
TREND_TIMEFRAME = '4h'
