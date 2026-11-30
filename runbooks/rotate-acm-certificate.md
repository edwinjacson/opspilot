# Rotate the TLS certificate on the CI load balancer

Owner: Platform team. Applies to the internal Application Load Balancer in front of the CI and test environments. Certificates are issued in AWS Certificate Manager (ACM).

## When to run

ACM sends an expiry event 45 days before a certificate expires. Imported certificates do not renew automatically and must be rotated by hand. Start no later than 14 days before expiry.

## Pre-checks

1. Raise a standard change ticket. CI load balancer certificate rotation is a pre-approved standard change.
2. Confirm the current certificate ARN and expiry:
   `aws acm describe-certificate --certificate-arn <current-arn> --query 'Certificate.NotAfter'`
3. Check that no release is running in the next 30 minutes.

## Steps

1. Import the new certificate:
   `aws acm import-certificate --certificate fileb://cert.pem --private-key fileb://key.pem --certificate-chain fileb://chain.pem`
2. Note the new certificate ARN from the output.
3. Add the new certificate to the HTTPS listener:
   `aws elbv2 add-listener-certificates --listener-arn <listener-arn> --certificates CertificateArn=<new-arn>`
4. Change the listener's default certificate:
   `aws elbv2 modify-listener --listener-arn <listener-arn> --certificates CertificateArn=<new-arn>`
5. Check the served certificate:
   `openssl s_client -connect ci.internal.example:443 -servername ci.internal.example </dev/null | openssl x509 -noout -enddate`

## Rollback

Set the listener default certificate back to the old ARN with `aws elbv2 modify-listener`. Do not delete the old certificate until the new one has been live for 7 days.

## Post-checks

Run one pipeline end to end. Update the certificate register in Confluence with the new expiry date and close the change ticket.
