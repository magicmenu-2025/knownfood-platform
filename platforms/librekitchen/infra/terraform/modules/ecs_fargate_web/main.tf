module "repository" {
  source = "../ecr"
  name   = "librekitchen-web-${var.environment}"
}
locals { launch = var.enabled && var.enable_domains }
resource "aws_ecs_cluster" "web" {
  count = local.launch ? 1 : 0
  name  = "${var.name}-web"
}
resource "aws_ecs_cluster_capacity_providers" "web" {
  count              = local.launch ? 1 : 0
  cluster_name       = aws_ecs_cluster.web[0].name
  capacity_providers = ["FARGATE_SPOT", "FARGATE"]
  default_capacity_provider_strategy {
    capacity_provider = "FARGATE_SPOT"
    weight            = 4
    base              = 0
  }
  default_capacity_provider_strategy {
    capacity_provider = "FARGATE"
    weight            = 1
  }
}
resource "aws_cloudwatch_log_group" "web" {
  count             = local.launch ? 1 : 0
  name              = "/ecs/${var.name}-web"
  retention_in_days = var.environment == "prod" ? 90 : 14
}
resource "aws_iam_role" "execution" {
  permissions_boundary = "arn:aws:iam::935087864170:policy/${var.name}-runtime-boundary"
  count                = local.launch ? 1 : 0
  name                 = "${var.name}-ecs-execution"
  assume_role_policy   = jsonencode({ Version = "2012-10-17", Statement = [{ Effect = "Allow", Principal = { Service = "ecs-tasks.amazonaws.com" }, Action = "sts:AssumeRole" }] })
}
resource "aws_iam_role_policy" "execution" {
  count = local.launch ? 1 : 0
  role  = aws_iam_role.execution[0].id
  policy = jsonencode({ Version = "2012-10-17", Statement = [
    { Effect = "Allow", Action = "ecr:GetAuthorizationToken", Resource = "*" },
    { Effect = "Allow", Action = ["ecr:BatchGetImage", "ecr:GetDownloadUrlForLayer", "ecr:BatchCheckLayerAvailability"], Resource = module.repository.arn },
  { Effect = "Allow", Action = ["logs:CreateLogStream", "logs:PutLogEvents"], Resource = "${aws_cloudwatch_log_group.web[0].arn}:*" }] })
}
resource "aws_ecs_task_definition" "web" {
  count                    = local.launch ? 1 : 0
  family                   = "${var.name}-web"
  requires_compatibilities = ["FARGATE"]
  network_mode             = "awsvpc"
  cpu                      = "256"
  memory                   = "512"
  execution_role_arn       = aws_iam_role.execution[0].arn
  runtime_platform {
    cpu_architecture        = "ARM64"
    operating_system_family = "LINUX"
  }
  container_definitions = jsonencode([{ name = "web", image = "${module.repository.url}${var.image}", essential = true, portMappings = [{ containerPort = 3000, protocol = "tcp" }],
    environment = [for k, v in { NEXT_PUBLIC_LIBREKITCHEN_API_URL = "https://api.${var.domain}", NEXT_PUBLIC_LIBREKITCHEN_WS_URL = "wss://ws.${var.domain}", NEXT_PUBLIC_KNOWNFOOD_API_URL = var.knownfood_url, NEXT_PUBLIC_MOCK_MODE = "false", LIBREKITCHEN_WS_TRANSPORT = "apigateway" } : { name = k, value = v }],
    healthCheck = { command = ["CMD-SHELL", "node -e \"fetch('http://127.0.0.1:3000/api/health').then(r=>process.exit(r.ok?0:1),()=>process.exit(1))\""], interval = 30, timeout = 5, retries = 3, startPeriod = 30 },
  logConfiguration = { logDriver = "awslogs", options = { "awslogs-group" = aws_cloudwatch_log_group.web[0].name, "awslogs-region" = "us-east-1", "awslogs-stream-prefix" = "web" } } }])
}
data "aws_ec2_managed_prefix_list" "cloudfront" {
  count = local.launch ? 1 : 0
  name  = "com.amazonaws.global.cloudfront.origin-facing"
}
resource "aws_security_group" "alb" {
  count       = local.launch ? 1 : 0
  name_prefix = "${var.name}-alb-"
  vpc_id      = var.vpc_id
}
resource "aws_vpc_security_group_ingress_rule" "origin" {
  count             = local.launch ? 1 : 0
  security_group_id = aws_security_group.alb[0].id
  prefix_list_id    = data.aws_ec2_managed_prefix_list.cloudfront[0].id
  ip_protocol       = "tcp"
  from_port         = 443
  to_port           = 443
}
resource "aws_vpc_security_group_ingress_rule" "redirect" {
  count             = local.launch ? 1 : 0
  security_group_id = aws_security_group.alb[0].id
  cidr_ipv4         = "0.0.0.0/0"
  ip_protocol       = "tcp"
  from_port         = 80
  to_port           = 80
}
resource "aws_vpc_security_group_egress_rule" "target" {
  count                        = local.launch ? 1 : 0
  security_group_id            = aws_security_group.alb[0].id
  referenced_security_group_id = var.ecs_sg
  ip_protocol                  = "tcp"
  from_port                    = 3000
  to_port                      = 3000
}
resource "aws_vpc_security_group_ingress_rule" "web" {
  count                        = local.launch ? 1 : 0
  security_group_id            = var.ecs_sg
  referenced_security_group_id = aws_security_group.alb[0].id
  ip_protocol                  = "tcp"
  from_port                    = 3000
  to_port                      = 3000
}
resource "aws_lb" "web" {
  count              = local.launch ? 1 : 0
  name               = "${var.name}-web"
  load_balancer_type = "application"
  subnets            = var.public_subnets
  security_groups    = [aws_security_group.alb[0].id]
}
resource "aws_lb_target_group" "web" {
  count       = local.launch ? 1 : 0
  name        = "${var.name}-web"
  vpc_id      = var.vpc_id
  port        = 3000
  protocol    = "HTTP"
  target_type = "ip"
  health_check { path = "/api/health" }
}
resource "aws_lb_listener" "redirect" {
  count             = local.launch ? 1 : 0
  load_balancer_arn = aws_lb.web[0].arn
  port              = 80
  protocol          = "HTTP"
  default_action {
    type = "redirect"
    redirect {
      host        = var.domain
      protocol    = "HTTPS"
      port        = "443"
      status_code = "HTTP_301"
    }
  }
}
resource "aws_lb_listener" "https" {
  count             = local.launch ? 1 : 0
  load_balancer_arn = aws_lb.web[0].arn
  port              = 443
  protocol          = "HTTPS"
  ssl_policy        = "ELBSecurityPolicy-TLS13-1-2-2021-06"
  certificate_arn   = var.certificate_arn
  default_action {
    type             = "forward"
    target_group_arn = aws_lb_target_group.web[0].arn
  }
}
resource "aws_ecs_service" "web" {
  count           = local.launch ? 1 : 0
  name            = "web"
  cluster         = aws_ecs_cluster.web[0].id
  task_definition = aws_ecs_task_definition.web[0].arn
  desired_count   = 1
  capacity_provider_strategy {
    capacity_provider = "FARGATE_SPOT"
    weight            = 4
    base              = 0
  }
  capacity_provider_strategy {
    capacity_provider = "FARGATE"
    weight            = 1
  }
  deployment_circuit_breaker {
    enable   = true
    rollback = true
  }
  network_configuration {
    subnets          = var.private_subnets
    security_groups  = [var.ecs_sg]
    assign_public_ip = false
  }
  load_balancer {
    target_group_arn = aws_lb_target_group.web[0].arn
    container_name   = "web"
    container_port   = 3000
  }
  health_check_grace_period_seconds = 60
  lifecycle { ignore_changes = [desired_count, task_definition] }
  depends_on = [aws_lb_listener.https, aws_ecs_cluster_capacity_providers.web, aws_iam_role_policy.execution]
}
resource "aws_appautoscaling_target" "web" {
  count              = local.launch ? 1 : 0
  service_namespace  = "ecs"
  scalable_dimension = "ecs:service:DesiredCount"
  resource_id        = "service/${aws_ecs_cluster.web[0].name}/${aws_ecs_service.web[0].name}"
  min_capacity       = 1
  max_capacity       = 3
}
resource "aws_appautoscaling_policy" "cpu" {
  count              = local.launch ? 1 : 0
  name               = "${var.name}-cpu"
  policy_type        = "TargetTrackingScaling"
  service_namespace  = aws_appautoscaling_target.web[0].service_namespace
  scalable_dimension = aws_appautoscaling_target.web[0].scalable_dimension
  resource_id        = aws_appautoscaling_target.web[0].resource_id
  target_tracking_scaling_policy_configuration {
    target_value = 70
    predefined_metric_specification { predefined_metric_type = "ECSServiceAverageCPUUtilization" }
  }
}
resource "aws_cloudfront_function" "canonical" {
  count   = local.launch ? 1 : 0
  name    = "${var.name}-canonical"
  runtime = "cloudfront-js-2.0"
  publish = true
  code    = templatefile("${path.module}/canonical.js.tftpl", { domain = var.domain })
}
data "aws_cloudfront_cache_policy" "uncached" {
  count = local.launch ? 1 : 0
  name  = "Managed-CachingDisabled"
}
data "aws_cloudfront_origin_request_policy" "viewer" {
  count = local.launch ? 1 : 0
  name  = "Managed-AllViewer"
}
resource "aws_cloudfront_distribution" "web" {
  count       = local.launch ? 1 : 0
  enabled     = true
  price_class = "PriceClass_100"
  aliases     = [var.domain, "www.${var.domain}"]
  origin {
    domain_name = aws_lb.web[0].dns_name
    origin_id   = "ecs"
    custom_origin_config {
      http_port              = 80
      https_port             = 443
      origin_protocol_policy = "https-only"
      origin_ssl_protocols   = ["TLSv1.2"]
      origin_read_timeout    = 60
    }
  }
  default_cache_behavior {
    target_origin_id         = "ecs"
    viewer_protocol_policy   = "redirect-to-https"
    allowed_methods          = ["GET", "HEAD", "OPTIONS", "POST", "PATCH", "PUT", "DELETE"]
    cached_methods           = ["GET", "HEAD"]
    cache_policy_id          = data.aws_cloudfront_cache_policy.uncached[0].id
    origin_request_policy_id = data.aws_cloudfront_origin_request_policy.viewer[0].id
    function_association {
      event_type   = "viewer-request"
      function_arn = aws_cloudfront_function.canonical[0].arn
    }
  }
  restrictions {
    geo_restriction { restriction_type = "none" }
  }
  viewer_certificate {
    acm_certificate_arn      = var.certificate_arn
    ssl_support_method       = "sni-only"
    minimum_protocol_version = "TLSv1.2_2021"
  }
}
