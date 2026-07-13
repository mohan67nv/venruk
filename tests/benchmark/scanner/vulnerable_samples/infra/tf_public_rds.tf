resource "aws_db_instance" "primary" {
  identifier          = "venruk-db"
  engine              = "postgres"
  instance_class      = "db.t3.micro"
  publicly_accessible = true
}
