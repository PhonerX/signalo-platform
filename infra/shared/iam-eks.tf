data "aws_caller_identity" "eks" {
  count = var.enable_eks ? 1 : 0
}

# Role du plan de controle EKS
resource "aws_iam_role" "eks_cluster" {
  count = var.enable_eks ? 1 : 0

  name = "signalo-eks-cluster"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect = "Allow"
      Principal = {
        Service = "eks.amazonaws.com"
      }
      Action = "sts:AssumeRole"
    }]
  })
}

resource "aws_iam_role_policy_attachment" "eks_cluster" {
  count = var.enable_eks ? 1 : 0

  role       = aws_iam_role.eks_cluster[0].name
  policy_arn = "arn:aws:iam::aws:policy/AmazonEKSClusterPolicy"
}

# Role des noeuds EC2
resource "aws_iam_role" "eks_nodes" {
  count = var.enable_eks ? 1 : 0

  name = "signalo-eks-nodes"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect = "Allow"
      Principal = {
        Service = "ec2.amazonaws.com"
      }
      Action = "sts:AssumeRole"
    }]
  })
}

resource "aws_iam_role_policy_attachment" "eks_nodes" {
  for_each = var.enable_eks ? toset([
    "AmazonEKSWorkerNodePolicy",
    "AmazonEC2ContainerRegistryPullOnly"
  ]) : toset([])

  role       = aws_iam_role.eks_nodes[0].name
  policy_arn = "arn:aws:iam::aws:policy/${each.key}"
}

# Role dedie au VPC CNI via EKS Pod Identity
resource "aws_iam_role" "eks_cni" {
  count = var.enable_eks ? 1 : 0

  name = "signalo-eks-cni"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect = "Allow"
      Principal = {
        Service = "pods.eks.amazonaws.com"
      }
      Action = [
        "sts:AssumeRole",
        "sts:TagSession"
      ]
      Condition = {
        StringEquals = {
          "aws:RequestTag/kubernetes-namespace"       = "kube-system"
          "aws:RequestTag/kubernetes-service-account" = "aws-node"
          "aws:RequestTag/eks-cluster-arn"            = "arn:aws:eks:eu-west-3:${data.aws_caller_identity.eks[0].account_id}:cluster/${local.eks_cluster_name}"
        }
      }
    }]
  })
}

resource "aws_iam_role_policy_attachment" "eks_cni" {
  count = var.enable_eks ? 1 : 0

  role       = aws_iam_role.eks_cni[0].name
  policy_arn = "arn:aws:iam::aws:policy/AmazonEKS_CNI_Policy"
}
