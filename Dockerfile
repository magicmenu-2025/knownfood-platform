FROM public.ecr.aws/lambda/python:3.11
COPY packages ./packages
COPY services ./services
COPY pyproject.toml alembic.ini ./
RUN pip install --no-cache-dir .
CMD ["services.api.main.handler"]
