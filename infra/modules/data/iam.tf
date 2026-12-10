resource "aws_iam_policy" "photos_application" {
  name        = "signalo-${var.environment}-photos-application"
  description = "Acces minimal aux photos Signalo ${var.environment}"

  policy = jsonencode({
    Version = "2012-10-17"

    Statement = [
      {
        Sid    = "CheckPhotosBucket"
        Effect = "Allow"
        Action = [
          "s3:ListBucket"
        ]
        Resource = local.photos_bucket_arn
      },
      {
        Sid    = "ReadWritePhotos"
        Effect = "Allow"
        Action = [
          "s3:GetObject",
          "s3:PutObject"
        ]
        Resource = [
          "${local.photos_bucket_arn}/photos/*",
          "${local.photos_bucket_arn}/thumbnails/*"
        ]
      }
    ]
  })
}
