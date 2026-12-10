locals {
  photo_retention_name = "signalo-${var.environment}-photo-retention"
}

resource "aws_cloudwatch_log_group" "photo_retention" {
  name              = "/aws/lambda/${local.photo_retention_name}"
  retention_in_days = 90
}

resource "aws_iam_role" "photo_retention" {
  name = local.photo_retention_name

  assume_role_policy = jsonencode({
    Version = "2012-10-17"

    Statement = [{
      Effect = "Allow"

      Principal = {
        Service = "lambda.amazonaws.com"
      }

      Action = "sts:AssumeRole"
    }]
  })
}

resource "aws_iam_role_policy" "photo_retention" {
  name = "photo-retention"
  role = aws_iam_role.photo_retention.id

  policy = jsonencode({
    Version = "2012-10-17"

    Statement = [
      {
        Sid      = "ListPhotoVersions"
        Effect   = "Allow"
        Action   = "s3:ListBucketVersions"
        Resource = local.photos_bucket_arn

        Condition = {
          StringLike = {
            "s3:prefix" = [
              "photos/*",
              "thumbnails/*"
            ]
          }
        }
      },
      {
        Sid    = "ReadPhotoVersionTags"
        Effect = "Allow"
        Action = "s3:GetObjectVersionTagging"

        Resource = [
          "${local.photos_bucket_arn}/photos/*",
          "${local.photos_bucket_arn}/thumbnails/*"
        ]
      },
      {
        Sid      = "PublishRetentionMetrics"
        Effect   = "Allow"
        Action   = "cloudwatch:PutMetricData"
        Resource = "*"

        Condition = {
          StringEquals = {
            "cloudwatch:namespace" = "Signalo/Retention"
          }
        }
      },
      {
        Sid    = "WriteFunctionLogs"
        Effect = "Allow"

        Action = [
          "logs:CreateLogStream",
          "logs:PutLogEvents"
        ]

        Resource = "${aws_cloudwatch_log_group.photo_retention.arn}:*"
      }
    ]
  })
}

resource "aws_lambda_function" "photo_retention" {

  lifecycle {
    precondition {
      condition     = var.retention_dry_run
      error_message = "La purge definitive reste soumise a validation."
    }

    precondition {
      condition = (
        var.retention_dry_run ||
        var.retention_reserved_concurrency == 1
      )

      error_message = "La purge definitive exige une concurrence reservee de 1."
    }
  }

  function_name = local.photo_retention_name
  description   = "Controle de la retention absolue des photos"

  role    = aws_iam_role.photo_retention.arn
  handler = "handler.lambda_handler"
  runtime = "python3.12"

  filename         = "/tmp/signalo-lambda/photo-retention.zip"
  source_code_hash = filebase64sha256("/tmp/signalo-lambda/photo-retention.zip")

  architectures                  = ["arm64"]
  memory_size                    = 256
  timeout                        = 300
  reserved_concurrent_executions = var.retention_reserved_concurrency

  environment {
    variables = {
      PHOTOS_BUCKET     = local.photos_bucket_id
      SIGNALO_ENV       = var.environment
      RETENTION_DRY_RUN = tostring(var.retention_dry_run)
    }
  }

  depends_on = [
    aws_iam_role_policy.photo_retention,
    aws_iam_role_policy.photo_retention_enforcement,
    aws_cloudwatch_log_group.photo_retention,
    aws_s3_bucket_versioning.photos
  ]
}

resource "aws_iam_role" "retention_scheduler" {
  name = "signalo-${var.environment}-retention-scheduler"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"

    Statement = [{
      Effect = "Allow"

      Principal = {
        Service = "scheduler.amazonaws.com"
      }

      Action = "sts:AssumeRole"
    }]
  })
}

resource "aws_iam_role_policy" "retention_scheduler" {
  name = "invoke-photo-retention"
  role = aws_iam_role.retention_scheduler.id

  policy = jsonencode({
    Version = "2012-10-17"

    Statement = [{
      Effect   = "Allow"
      Action   = "lambda:InvokeFunction"
      Resource = aws_lambda_function.photo_retention.arn
    }]
  })
}

resource "aws_scheduler_schedule" "photo_retention" {
  name        = local.photo_retention_name
  description = "Controle quotidien de la retention des photos"

  schedule_expression          = "cron(0 1 * * ? *)"
  schedule_expression_timezone = "UTC"
  state                        = "ENABLED"

  flexible_time_window {
    mode = "OFF"
  }

  target {
    arn      = aws_lambda_function.photo_retention.arn
    role_arn = aws_iam_role.retention_scheduler.arn
    input    = "{}"

    retry_policy {
      maximum_event_age_in_seconds = 900
      maximum_retry_attempts       = 2
    }
  }

  depends_on = [
    aws_iam_role_policy.retention_scheduler
  ]
}

resource "aws_cloudwatch_metric_alarm" "retention_unhealthy" {
  alarm_name        = "signalo-${var.environment}-retention-unhealthy"
  alarm_description = "Versions expirees ou historiques S3 invalides"

  namespace   = "Signalo/Retention"
  metric_name = "RetentionUnhealthy"

  dimensions = {
    Environment = var.environment
  }

  statistic           = "Maximum"
  period              = 86400
  evaluation_periods  = 1
  datapoints_to_alarm = 1

  comparison_operator = "GreaterThanOrEqualToThreshold"
  threshold           = 1
  treat_missing_data  = "missing"

  depends_on = [
    aws_sns_topic_policy.data_alerts
  ]

  alarm_actions = [aws_sns_topic.data_alerts.arn]
  ok_actions    = [aws_sns_topic.data_alerts.arn]
}

resource "aws_cloudwatch_metric_alarm" "retention_scan_missing" {
  alarm_name        = "signalo-${var.environment}-retention-scan-missing"
  alarm_description = "Absence de controle quotidien de retention"

  namespace   = "Signalo/Retention"
  metric_name = "ScanCompleted"

  dimensions = {
    Environment = var.environment
  }

  statistic           = "Sum"
  period              = 86400
  evaluation_periods  = 1
  datapoints_to_alarm = 1

  comparison_operator = "LessThanThreshold"
  threshold           = 1
  treat_missing_data  = "breaching"

  depends_on = [
    aws_sns_topic_policy.data_alerts
  ]

  alarm_actions = [aws_sns_topic.data_alerts.arn]
  ok_actions    = [aws_sns_topic.data_alerts.arn]
}

resource "aws_cloudwatch_metric_alarm" "retention_errors" {
  alarm_name        = "signalo-${var.environment}-retention-errors"
  alarm_description = "Erreur execution Lambda retention S3"

  namespace   = "AWS/Lambda"
  metric_name = "Errors"

  dimensions = {
    FunctionName = aws_lambda_function.photo_retention.function_name
  }

  statistic           = "Sum"
  period              = 300
  evaluation_periods  = 1
  datapoints_to_alarm = 1

  comparison_operator = "GreaterThanOrEqualToThreshold"
  threshold           = 1
  treat_missing_data  = "notBreaching"

  depends_on = [
    aws_sns_topic_policy.data_alerts
  ]

  alarm_actions = [aws_sns_topic.data_alerts.arn]
}

resource "aws_iam_role_policy" "photo_retention_enforcement" {
  count = var.retention_dry_run ? 0 : 1

  name = "photo-retention-enforcement"
  role = aws_iam_role.photo_retention.id

  policy = jsonencode({
    Version = "2012-10-17"

    Statement = [{
      Sid    = "DeleteExpiredPhotoVersions"
      Effect = "Allow"
      Action = "s3:DeleteObjectVersion"

      Resource = [
        "${local.photos_bucket_arn}/photos/*",
        "${local.photos_bucket_arn}/thumbnails/*"
      ]
    }]
  })
}
