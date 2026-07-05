resource "aws_iam_policy" "admin" {
  name = "admin-all"
  policy = jsonencode({
    Statement = [{
      Effect   = "Allow"
      Action   = "*"
      Resource = "*"
    }]
  })
}
