terraform {
  required_version = ">= 1.11"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.0"
    }
  }
}

provider "aws" {
  region = "ap-south-1" # Mumbai
}

variable "email" {
  type = string
}

data "aws_caller_identity" "me" {}

resource "aws_budgets_budget" "monthly" {
  name         = "shop-monthly"
  budget_type  = "COST"
  limit_amount = "20"
  limit_unit   = "USD"
  time_unit    = "MONTHLY"

  cost_types {
    include_credit = false # alert even while credits cover the bill
  }

  dynamic "notification" {
    for_each = [25, 50, 100]
    content {
      comparison_operator        = "GREATER_THAN"
      threshold                  = notification.value
      threshold_type             = "PERCENTAGE"
      notification_type          = "ACTUAL"
      subscriber_email_addresses = [var.email]
    }
  }
}

resource "aws_s3_bucket" "state" {
  bucket = "shop-tfstate-${data.aws_caller_identity.me.account_id}"
}

resource "aws_s3_bucket_versioning" "state" {
  bucket = aws_s3_bucket.state.id
  versioning_configuration {
    status = "Enabled"
  }
}

resource "aws_ecr_repository" "app" {
  for_each = toset(["auth", "product", "order"])
  name     = "shop-${each.key}"
  image_scanning_configuration {
    scan_on_push = true
  }
}

output "state_bucket" {
  value = aws_s3_bucket.state.bucket
}
