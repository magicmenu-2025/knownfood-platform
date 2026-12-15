FROM public.ecr.aws/lambda/python:3.11
COPY packages ./packages
COPY services ./services
COPY pyproject.toml alembic.ini ./
# Lambda Python 3.11 uses Amazon Linux 2. Select a compatible Pillow wheel.
RUN pip install --no-cache-dir --only-binary=Pillow .
CMD ["services.api.main.handler"]
