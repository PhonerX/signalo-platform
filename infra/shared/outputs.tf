output "vpc_id" {
  description = "Identifiant du VPC Signalo"
  value       = aws_vpc.main.id
}

output "public_subnet_ids" {
  description = "Sous-reseaux publics"
  value       = values(aws_subnet.public)[*].id
}

output "app_subnet_ids" {
  description = "Sous-reseaux applicatifs prives"
  value       = values(aws_subnet.app)[*].id
}

output "test_data_subnet_ids" {
  description = "Sous-reseaux de donnees de recette"
  value       = values(aws_subnet.test_data)[*].id
}

output "prod_data_subnet_ids" {
  description = "Sous-reseaux de donnees de production"
  value       = values(aws_subnet.prod_data)[*].id
}

output "nat_public_ips" {
  description = "Adresses IP publiques des NAT Gateways"
  value       = values(aws_eip.nat)[*].public_ip
}

output "security_group_ids" {
  description = "Identifiants des groupes de securite Signalo"
  value = {
    for name, sg in aws_security_group.role : name => sg.id
  }
}

output "eks_workload_identity" {
  description = "Informations EKS pour les identites applicatives"

  value = var.enable_eks ? {
    name = aws_eks_cluster.main[0].name
    arn  = aws_eks_cluster.main[0].arn
  } : null
}


output "ecr_repository_name" {
  description = "Nom du registre prive Signalo"
  value       = aws_ecr_repository.signalo.name
}

output "ecr_repository_url" {
  description = "URL du registre prive Signalo"
  value       = aws_ecr_repository.signalo.repository_url
}

output "ecr_repository_arn" {
  description = "ARN du registre prive Signalo"
  value       = aws_ecr_repository.signalo.arn
}
