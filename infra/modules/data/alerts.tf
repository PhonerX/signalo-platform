data "aws_caller_identity" "alerts" {}

resource "aws_kms_key" "data_alerts" {
  description             = "Chiffrement des alertes Signalo ${var.environment}"
  deletion_window_in_days = 7
  enable_key_rotation     = true

  policy = jsonencode({
    Version = "2012-10-17"

    Statement = [
      {
        Sid    = "EnableAccountIAMPermissions"
        Effect = "Allow"

        Principal = {
          AWS = "arn:aws:iam::${data.aws_caller_identity.alerts.account_id}:root"
        }

        Action   = "kms:*"
        Resource = "*"
      },
      {
        Sid    = "AllowCloudWatchEncryption"
        Effect = "Allow"

        Principal = {
          Service = "cloudwatch.amazonaws.com"
        }

        Action = [
          "kms:GenerateDataKey*",
          "kms:Decrypt"
        ]

        Resource = "*"
      },
      {
        Sid    = "AllowSNSEncryption"
        Effect = "Allow"

        Principal = {
          Service = "sns.amazonaws.com"
        }

        Action = [
          "kms:GenerateDataKey*",
          "kms:Decrypt"
        ]

        Resource = "*"
      }
    ]
  })
}

resource "aws_kms_alias" "data_alerts" {
  name          = "alias/signalo-${var.environment}-data-alerts"
  target_key_id = aws_kms_key.data_alerts.key_id
}

resource "aws_sns_topic_policy" "data_alerts" {
  arn = aws_sns_topic.data_alerts.arn

  policy = jsonencode({
    Version = "2012-10-17"

    Statement = [
      {
        Sid    = "AllowAccountAdministration"
        Effect = "Allow"

        Principal = {
          AWS = "arn:aws:iam::${data.aws_caller_identity.alerts.account_id}:root"
        }

        Action = [
          "sns:GetTopicAttributes",
          "sns:SetTopicAttributes",
          "sns:AddPermission",
          "sns:RemovePermission",
          "sns:DeleteTopic",
          "sns:Subscribe",
          "sns:ListSubscriptionsByTopic",
          "sns:Publish"
        ]
        Resource = aws_sns_topic.data_alerts.arn
      },
      {
        Sid    = "AllowSignaloCloudWatchAlarms"
        Effect = "Allow"

        Principal = {
          Service = "cloudwatch.amazonaws.com"
        }

        Action   = "sns:Publish"
        Resource = aws_sns_topic.data_alerts.arn

        Condition = {
          StringEquals = {
            "aws:SourceAccount" = data.aws_caller_identity.alerts.account_id
          }

          ArnLike = {
            "aws:SourceArn" = "arn:aws:cloudwatch:eu-west-3:${data.aws_caller_identity.alerts.account_id}:alarm:signalo-${var.environment}-*"
          }
        }
      }
    ]
  })
}
