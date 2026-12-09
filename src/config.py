# config.py
import os

# 尝试从 .env 文件加载环境变量
def _load_dotenv():
    env_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), '.env')
    if os.path.exists(env_path):
        with open(env_path, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith('#') or '=' not in line:
                    continue
                key, value = line.split('=', 1)
                os.environ.setdefault(key.strip(), value.strip())

_load_dotenv()

# DeepSeek API 配置 (OpenAI兼容模式)
# 密钥只从 .env / 环境变量读取，不要把真实密钥写回仓库
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "")
DEEPSEEK_BASE_URL = "https://api.deepseek.com"           # DeepSeek官方端点
DEEPSEEK_MODEL = "deepseek-v4-pro"                      # 主力专业模型
# DEEPSEEK_MODEL = "deepseek-v4-flash"                  # 可选的轻量模型

# 所有 OpenAI 客户端通用请求头：仅声明 gzip，规避 httpx2 的 brotli 解码 bug
# （brotli 1.1.0 的 process() 不接受 httpx2 传入的 output_buffer_limit 关键字参数，导致 APIConnectionError）
OPENAI_DEFAULT_HEADERS = {"Accept-Encoding": "gzip"}

# DeepSeek 思考模式强度：'low', 'medium', 'high'
DEEPSEEK_REASONING_EFFORT = "medium"

# 用户自定义图片目录
USER_IMAGES_DIR = "user_images"

# 以下配置保持不变
USER_DB_FILE = "users.json"
MAX_AGENT_ROUNDS = 5
# 图片搜索配置（在 https://www.pexels.com/api/ 免费注册获取 Key）
PEXELS_API_KEY = os.getenv("PEXELS_API_KEY", "")
PEXELS_API_URL = "https://api.pexels.com/v1/search"
# Pixabay 作为备选图片源（在 https://pixabay.com/api/docs/ 免费注册获取 Key）
PIXABAY_API_KEY = os.getenv("PIXABAY_API_KEY", "")
PIXABAY_API_URL = "https://pixabay.com/api/"

# AI 文生图兜底（Pollinations；匿名免费额度有限，可在 https://pollinations.ai 获取免费 token 提升额度）
AI_IMAGE_GEN_ENABLED = True
POLLINATIONS_IMAGE_URL = "https://image.pollinations.ai/prompt/"
POLLINATIONS_TOKEN = os.getenv("POLLINATIONS_TOKEN", "")