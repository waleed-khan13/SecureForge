terraform { required_version = ">= 1.0" }
resource "aws_s3_bucket" "demo" {
  bucket = "secureforge-example-only"
  tags = {
    Purpose = "offline static analysis"
  }
}
