resource "aws_s3_bucket" "logs" {
  bucket = "venruk-logs-unencrypted"
  acl    = "private"
}
