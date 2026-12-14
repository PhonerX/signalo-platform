# Identite dediee a la publication des packages de livraison.
# Aucun droit de deploiement ou d'approbation.

variable "enable_release_publisher" {
  description = "Activer le role de publication des packages"
  type        = bool
  default     = false
}

variable "release_publisher_operator_arn" {
  description = "ARN IAM de l'operateur autorise a assumer le role"
  type        = string
  default     = null

  validation {
    condition = var.release_publisher_operator_arn == null ? true : (
      can(regex(
        "^arn:aws:iam::[0-9]{12}:(role|user)/[A-Za-z0-9+=,.@_/-]+$",
        var.release_publisher_operator_arn
      ))
    )

    error_message = "Un ARN IAM utilisateur ou role explicite est requis."
  }
}

data "aws_caller_identity" "release_publisher" {
  count = var.enable_release_publisher ? 1 : 0
}

resource "aws_iam_role" "release_publisher" {
  count = var.enable_release_publisher ? 1 : 0

  name                 = "signalo-release-publisher"
  max_session_duration = 3600

  assume_role_policy = jsonencode({
    Version = "2012-10-17"

    Statement = [
      merge(
        {
          Sid    = "AuthorizedReleaseOperator"
          Effect = "Allow"

          Principal = {
            AWS = var.release_publisher_operator_arn
          }

          Action = "sts:AssumeRole"
        },
        can(regex(
          "^arn:aws:iam::[0-9]{12}:user/",
          var.release_publisher_operator_arn
          )) ? {
          Condition = {
            Bool = {
              "aws:MultiFactorAuthPresent" = "true"
            }
          }
        } : {}
      )
    ]
  })

  lifecycle {
    precondition {
      condition = (
        var.release_publisher_operator_arn == null
        ? false
        : startswith(
          var.release_publisher_operator_arn,
          "arn:aws:iam::${data.aws_caller_identity.release_publisher[0].account_id}:"
        )
      )

      error_message = "L'operateur doit appartenir au compte AWS courant."
    }
  }

  tags = {
    Name    = "signalo-release-publisher"
    Purpose = "Controlled deployment package publication"
  }
}

resource "aws_iam_role_policy" "release_publisher" {
  count = var.enable_release_publisher ? 1 : 0

  name = "signalo-release-publisher-permissions"
  role = aws_iam_role.release_publisher[0].name

  policy = jsonencode({
    Version = "2012-10-17"

    Statement = [
      {
        Sid    = "ReadStandardCIDescriptors"
        Effect = "Allow"

        Action = [
          "s3:GetObject",
          "s3:GetObjectVersion"
        ]

        Resource = [
          "${aws_s3_bucket.ci_sources.arn}/validated-deliveries/*/*.json"
        ]
      },
      {
        Sid    = "ReadPublishedPackageVersions"
        Effect = "Allow"

        Action = [
          "s3:GetObjectVersion"
        ]

        Resource = [
          "${aws_s3_bucket.cd_artifacts.arn}/releases/*"
        ]
      },
      {
        Sid    = "PublishNewReleasePackages"
        Effect = "Allow"

        Action = [
          "s3:PutObject"
        ]

        Resource = [
          "${aws_s3_bucket.cd_artifacts.arn}/releases/*"
        ]

        Condition = {
          StringEquals = {
            "s3:if-none-match"                = "*"
            "s3:x-amz-server-side-encryption" = "AES256"
          }
        }
      },
      {
        Sid    = "DescribeSignaloImages"
        Effect = "Allow"

        Action = [
          "ecr:DescribeRepositories",
          "ecr:DescribeImages"
        ]

        Resource = aws_ecr_repository.signalo.arn
      },
      {
        Sid    = "DenyTrainingDeliveries"
        Effect = "Deny"

        Action = [
          "s3:GetObject",
          "s3:GetObjectVersion"
        ]

        Resource = [
          "${aws_s3_bucket.ci_sources.arn}/training-deliveries/*"
        ]
      },
      {
        Sid    = "DenyReleaseDeletion"
        Effect = "Deny"

        Action = [
          "s3:DeleteObject",
          "s3:DeleteObjectVersion"
        ]

        Resource = [
          "${aws_s3_bucket.cd_artifacts.arn}/releases/*"
        ]
      }
    ]
  })
}

output "release_publisher_role_arn" {
  description = "ARN du role de publication controlee"
  value = (
    var.enable_release_publisher
    ? aws_iam_role.release_publisher[0].arn
    : null
  )
}
