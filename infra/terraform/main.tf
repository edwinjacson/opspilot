terraform {
  required_version = ">= 1.6"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
  # Configure a remote backend (S3 + DynamoDB lock) before using this in a shared account.
}

provider "aws" {
  region = var.region
  default_tags {
    tags = {
      project    = "opspilot"
      managed-by = "terraform"
    }
  }
}

data "aws_caller_identity" "current" {}

# ---------- Container registry ----------

resource "aws_ecr_repository" "opspilot" {
  name                 = "opspilot"
  image_tag_mutability = "IMMUTABLE"
  image_scanning_configuration {
    scan_on_push = true
  }
}

resource "aws_ecr_lifecycle_policy" "keep_recent" {
  repository = aws_ecr_repository.opspilot.name
  policy = jsonencode({
    rules = [{
      rulePriority = 1
      description  = "Keep the last 10 images"
      selection = {
        tagStatus   = "any"
        countType   = "imageCountMoreThan"
        countNumber = 10
      }
      action = { type = "expire" }
    }]
  })
}

# ---------- IAM ----------

# Lets App Runner pull the image from ECR.
resource "aws_iam_role" "apprunner_access" {
  name = "opspilot-apprunner-ecr-access"
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Principal = { Service = "build.apprunner.amazonaws.com" }
      Action    = "sts:AssumeRole"
    }]
  })
}

resource "aws_iam_role_policy_attachment" "apprunner_ecr" {
  role       = aws_iam_role.apprunner_access.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AWSAppRunnerServicePolicyForECRAccess"
}

# The running container's role: may call only the two Bedrock models it uses.
resource "aws_iam_role" "instance" {
  name = "opspilot-instance"
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Principal = { Service = "tasks.apprunner.amazonaws.com" }
      Action    = "sts:AssumeRole"
    }]
  })
}

resource "aws_iam_role_policy" "bedrock_invoke" {
  name = "bedrock-invoke"
  role = aws_iam_role.instance.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect = "Allow"
      Action = ["bedrock:InvokeModel"]
      Resource = [
        # Sonnet 4.5 is invoked via a geo inference profile; the underlying FM must also be allowed.
        "arn:aws:bedrock:${var.region}:*:inference-profile/${var.bedrock_model_id}",
        "arn:aws:bedrock:*::foundation-model/anthropic.claude-sonnet-4-5-20250929-v1:0",
        "arn:aws:bedrock:${var.region}::foundation-model/${var.bedrock_embed_model_id}",
      ]
    }]
  })
}

# ---------- Service ----------

resource "aws_apprunner_service" "opspilot" {
  service_name = "opspilot"

  source_configuration {
    auto_deployments_enabled = false
    authentication_configuration {
      access_role_arn = aws_iam_role.apprunner_access.arn
    }
    image_repository {
      image_identifier      = "${aws_ecr_repository.opspilot.repository_url}:${var.image_tag}"
      image_repository_type = "ECR"
      image_configuration {
        port = "8080"
        runtime_environment_variables = {
          OPSPILOT_LLM                 = "bedrock"
          OPSPILOT_RETRIEVER           = "bedrock"
          OPSPILOT_BEDROCK_MODEL       = var.bedrock_model_id
          OPSPILOT_BEDROCK_EMBED_MODEL = var.bedrock_embed_model_id
          AWS_REGION                   = var.region
        }
      }
    }
  }

  instance_configuration {
    cpu               = "1024"
    memory            = "2048"
    instance_role_arn = aws_iam_role.instance.arn
  }

  health_check_configuration {
    protocol = "HTTP"
    path     = "/healthz"
  }
}
