resource "aws_s3_bucket" "ci_sources" {
  bucket_prefix = "signalo-ci-sources-"
  force_destroy = false

  lifecycle {
    prevent_destroy = true
  }

  tags = {
    Name    = "signalo-ci-sources"
    Purpose = "Application release archives"
  }
}

resource "aws_s3_bucket_versioning" "ci_sources" {
  bucket = aws_s3_bucket.ci_sources.id

  versioning_configuration {
    status = "Enabled"
  }
}

resource "aws_s3_bucket_server_side_encryption_configuration" "ci_sources" {
  bucket = aws_s3_bucket.ci_sources.id

  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}

resource "aws_s3_bucket_public_access_block" "ci_sources" {
  bucket = aws_s3_bucket.ci_sources.id

  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_s3_bucket_ownership_controls" "ci_sources" {
  bucket = aws_s3_bucket.ci_sources.id

  rule {
    object_ownership = "BucketOwnerEnforced"
  }
}

resource "aws_s3_bucket_policy" "ci_sources" {
  bucket = aws_s3_bucket.ci_sources.id

  policy = jsonencode({
    Version = "2012-10-17"

    Statement = [
      {
        Sid       = "DenyInsecureTransport"
        Effect    = "Deny"
        Principal = "*"
        Action    = "s3:*"

        Resource = [
          aws_s3_bucket.ci_sources.arn,
          "${aws_s3_bucket.ci_sources.arn}/*"
        ]

        Condition = {
          Bool = {
            "aws:SecureTransport" = "false"
          }
        }
      },
      {
        Sid       = "DenyUnconditionalDeliveryWrites"
        Effect    = "Deny"
        Principal = "*"
        Action    = "s3:PutObject"

        Resource = [
          "${aws_s3_bucket.ci_sources.arn}/validated-deliveries/*",
          "${aws_s3_bucket.ci_sources.arn}/training-deliveries/*"
        ]

        Condition = {
          StringNotEquals = {
            "s3:if-none-match" = "*"
          }
        }
      }
    ]
  })

  depends_on = [
    aws_s3_bucket_public_access_block.ci_sources
  ]
}

output "ci_sources_bucket_name" {
  description = "Bucket prive des archives applicatives Signalo"
  value       = aws_s3_bucket.ci_sources.id
}

output "ci_sources_bucket_arn" {
  description = "ARN du bucket des sources CI/CD"
  value       = aws_s3_bucket.ci_sources.arn
}
