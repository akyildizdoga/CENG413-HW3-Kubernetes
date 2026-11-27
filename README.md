# CENG413 HW-3: Run Your HW-2 App on Kubernetes

## 1. Project Overview

This project deploys the Flask application from HW-2 on Kubernetes using a Redis backend. The application was built and tested in the Killercoda Kubernetes playground.

The project includes:

- Flask application with two replicas
- Redis deployment with persistent storage
- Kubernetes Deployments and ClusterIP Services
- ConfigMap for application settings
- Secret for Redis authentication
- Readiness and liveness probes
- CPU and memory requests and limits
- Container security settings

## 2. Architecture

The application Service exposes port 8000 and distributes requests to the ready Flask Pods.

The Redis Service is named `cache` and exposes port 6379. Both application replicas use the same Redis backend.

Redis uses a 1 Gi PersistentVolumeClaim named `redis-pvc`.

## 3. Build and Import the Application Image

Open a Killercoda Kubernetes playground and transfer the project files into the environment.

Run the following commands from the project directory:

```bash
kubectl get nodes

docker build -t ceng413-hw3-app:1.0.0 .

docker save ceng413-hw3-app:1.0.0 -o /tmp/hw3-app.tar

ctr -n k8s.io images import /tmp/hw3-app.tar

scp /tmp/hw3-app.tar node01:/tmp/hw3-app.tar

ssh node01 'ctr -n k8s.io images import /tmp/hw3-app.tar'
```

The application uses the pinned image tag `1.0.0` and the `IfNotPresent` image pull policy.

Verify that the image is available on both nodes:

```bash
crictl images | grep ceng413
ssh node01 'crictl images | grep ceng413'
```

## 4. Validate the Kubernetes Manifests

```bash
kubectl apply --dry-run=client -f k8s/
```

All six Kubernetes resources passed client-side dry-run validation.

## 5. Create the Redis Secret

```bash
kubectl create secret generic redis-secret \
  --from-literal=password=demo-not-a-real-password

kubectl get secret redis-secret
```

The password above is a demonstration value, not a real credential.

The Secret is created separately from the YAML manifests. The application and Redis deployments reference it using `secretKeyRef`.

## 6. Deploy the Application

```bash
kubectl apply -f k8s/
```

Check the deployed resources:

```bash
kubectl get pods
kubectl get deployments
kubectl get svc
kubectl get pvc
```

Wait until all three Pods are Running and Ready.

## 7. ConfigMap and Secret

Application settings are provided through the `app-config` ConfigMap.

The Redis password is provided through the `redis-secret` Secret rather than being hardcoded in the application image.

## 8. Health Probes

The application uses two separate HTTP endpoints:

- `/health`: Liveness probe that checks whether the Flask application is running.
- `/ready`: Readiness probe that checks whether the application can connect to Redis.

A failed readiness probe prevents a Pod from receiving normal Service traffic without restarting its container.

A repeatedly failed liveness probe causes Kubernetes to restart the container.

## 9. Resource Management

Each application container uses the following resource settings:

| Resource | Request | Limit |
|---|---|---|
| CPU | 100m | 500m |
| Memory | 64Mi | 256Mi |

The application Pod was observed to have the Burstable QoS class.

## 10. Application Testing

Get the application Service IP:

```bash
APP_IP=$(kubectl get svc app -o jsonpath='{.spec.clusterIP}')
```

Test the application endpoints:

```bash
curl http://$APP_IP:8000/health
curl http://$APP_IP:8000/ready
curl http://$APP_IP:8000/greet
curl http://$APP_IP:8000/visit
curl http://$APP_IP:8000/visit
curl http://$APP_IP:8000/whoami
```

Observed results:

- `/health` returned `{"status":"ok"}`.
- `/ready` returned `{"status":"ready"}`.
- `/greet` returned `{"message":"Welcome, world!"}`.
- `/visit` returned Redis storage and incremented the visit counter from 1 to 2.
- `/whoami` returned the hostname of an application Pod.

These results confirmed that the application was accessible through its Service and successfully communicated with Redis.

## 11. Bonus: Readiness Failure Experiment

A controlled experiment was performed to simulate the removal of the readiness endpoint by making it return HTTP 404.

Select one application Pod:

```bash
POD=$(kubectl get pods -l app=hw3-app -o jsonpath='{.items[0].metadata.name}')
```

Disable its readiness endpoint:

```bash
kubectl exec "$POD" -- touch /tmp/disable-readiness

sleep 15

kubectl get pods

kubectl get endpointslices -l kubernetes.io/service-name=app \
  -o custom-columns='POD:.endpoints[*].targetRef.name,READY:.endpoints[*].conditions.ready'
```

Observed results:

- One application Pod became 0/1 Ready.
- The other application Pod remained 1/1 Ready.
- Both application Pods remained Running.
- The restart count remained zero.
- EndpointSlice readiness conditions became false and true.

The affected Pod was excluded from normal Service traffic without being restarted.

Restore the readiness endpoint:

```bash
kubectl exec "$POD" -- rm -f /tmp/disable-readiness

sleep 15

kubectl get pods

kubectl get endpointslices -l kubernetes.io/service-name=app \
  -o custom-columns='POD:.endpoints[*].targetRef.name,READY:.endpoints[*].conditions.ready'
```

Both application Pods returned to 1/1 Ready. EndpointSlice readiness conditions returned to true and true, with zero container restarts.

## 12. Troubleshooting

During initial testing, the application Service had no endpoints because its selector did not match the application Pod labels.

The Service selector was corrected to:

```yaml
selector:
  app: hw3-app
```

After applying the corrected configuration, both application Pod IP addresses appeared in the EndpointSlice and the application endpoint tests succeeded.

The corrected configuration is included in the submitted project.

## 13. Final Results

The final Kubernetes environment showed:

- Two application Pods Running and Ready
- One Redis Pod Running and Ready
- Zero container restarts
- Application Deployment: 2/2 available
- Redis Deployment: 1/1 available
- Application Service: port 8000
- Redis Service: port 6379
- Redis PVC: Bound, 1 Gi

## 14. Screenshots

The `screenshots/` directory contains 11 screenshots documenting the deployment, configuration, application tests, readiness failure experiment, recovery, and final cluster status.

## 15. Conclusion

The HW-2 application was successfully deployed and tested on Kubernetes. The project demonstrates application configuration, Secret-based authentication, health probes, resource management, persistent storage, and readiness-based traffic management.
