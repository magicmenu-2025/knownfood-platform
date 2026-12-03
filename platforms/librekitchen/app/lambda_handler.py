from mangum import Mangum

from app.aws_secrets import lambda_settings
from app.main import create_app

handler = Mangum(create_app(lambda_settings()))
