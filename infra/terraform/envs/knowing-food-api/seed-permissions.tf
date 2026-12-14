# The seed task reads the two checksum-verified public archives copied at intake.
resource "aws_iam_role_policy" "physics_ingest" {
  for_each = toset(["knownfood-staging", "knownfood-prod"])
  name     = "read-culinary-physics-usda-archives"
  role     = "${each.key}-ingest"
  policy = jsonencode({
    Version = "2012-10-17", Statement = [{
      Effect = "Allow", Action = "s3:GetObject",
      Resource = [for hash in [
        "dd414cc9f1a132626bad354ef6655972c78b44aff14f16114dc899708663c579",
        "0fe8ae486a2c8eb42cb96413f058deb51863a46c8fb8eeb4b1fb45006dd338ef"
      ] : "arn:aws:s3:::${each.key}-908244053445-raw-bronze/usda_fdc/${hash}.zip"]
    }]
  })
}
