locals {
  backup_monitor_name = "signalo-${var.environment}-backup-monitor"
}

resource "aws_cloudwatch_log_group" "backup_monitor" {
  name              = "/aws/lambda/${local.backup_monitor_name}"
  retention_in_days = 90
}

resource "aws_iam_role" "backup_monitor" {
  name = local.backup_monitor_name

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

resource "aws_iam_role_policy" "backup_monitor" {
  name = "backup-monitor"
  role = aws_iam_role.backup_monitor.id

  policy = jsonencode({
    Version = "2012-10-17"

    Statement = [
      {
        Sid      = "ReadDatabaseStatus"
        Effect   = "Allow"
        Action   = "rds:DescribeDBInstances"
        Resource = aws_db_instance.postgres.arn
      },
      {
        Sid      = "PublishBackupMetrics"
        Effect   = "Allow"
        Action   = "cloudwatch:PutMetricData"
        Resource = "*"

        Condition = {
          StringEquals = {
            "cloudwatch:namespace" = "Signalo/Backups"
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

        Resource = "${aws_cloudwatch_log_group.backup_monitor.arn}:*"
      }
    ]
  })
}

resource "aws_lambda_function" "backup_monitor" {
  function_name = local.backup_monitor_name
  description   = "Surveillance du dernier point de restauration RDS"

  role    = aws_iam_role.backup_monitor.arn
  handler = "handler.lambda_handler"
  runtime = "python3.12"

  filename         = "/tmp/signalo-lambda/backup-monitor.zip"
  source_code_hash = filebase64sha256("/tmp/signalo-lambda/backup-monitor.zip")

  architectures = ["arm64"]
  memory_size   = 128
  timeout       = 30

  environment {
    variables = {
      DB_IDENTIFIER = aws_db_instance.postgres.identifier
      SIGNALO_ENV   = var.environment
    }
  }

  depends_on = [
    aws_iam_role_policy.backup_monitor,
    aws_cloudwatch_log_group.backup_monitor
  ]
}

resource "aws_iam_role" "backup_scheduler" {
  name = "signalo-${var.environment}-backup-scheduler"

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

resource "aws_iam_role_policy" "backup_scheduler" {
  name = "invoke-backup-monitor"
  role = aws_iam_role.backup_scheduler.id

  policy = jsonencode({
    Version = "2012-10-17"

    Statement = [{
      Effect   = "Allow"
      Action   = "lambda:InvokeFunction"
      Resource = aws_lambda_function.backup_monitor.arn
    }]
  })
}

resource "aws_scheduler_schedule" "backup_monitor" {
  name        = local.backup_monitor_name
  description = "Controle RDS toutes les 15 minutes"

  schedule_expression = "rate(15 minutes)"
  state               = "ENABLED"

  flexible_time_window {
    mode = "OFF"
  }

  target {
    arn      = aws_lambda_function.backup_monitor.arn
    role_arn = aws_iam_role.backup_scheduler.arn
    input    = "{}"

    retry_policy {
      maximum_event_age_in_seconds = 300
      maximum_retry_attempts       = 2
    }
  }

  depends_on = [
    aws_iam_role_policy.backup_scheduler
  ]
}

resource "aws_sns_topic" "data_alerts" {
  name              = "signalo-${var.environment}-data-alerts"
  kms_master_key_id = aws_kms_key.data_alerts.arn
}

resource "aws_cloudwatch_metric_alarm" "backup_unhealthy" {
  alarm_name        = "signalo-${var.environment}-backup-unhealthy"
  alarm_description = "Dernier point de restauration trop ancien ou indisponible"

  namespace   = "Signalo/Backups"
  metric_name = "BackupUnhealthy"

  dimensions = {
    Environment          = var.environment
    DBInstanceIdentifier = aws_db_instance.postgres.identifier
  }

  statistic           = "Maximum"
  period              = 900
  evaluation_periods  = 1
  datapoints_to_alarm = 1

  comparison_operator = "GreaterThanOrEqualToThreshold"
  threshold           = 1
  treat_missing_data  = "breaching"

  depends_on = [
    aws_sns_topic_policy.data_alerts
  ]

  alarm_actions = [aws_sns_topic.data_alerts.arn]
  ok_actions    = [aws_sns_topic.data_alerts.arn]
}
