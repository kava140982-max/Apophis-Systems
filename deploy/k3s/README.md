# k3s deployment

Dieses Manifest-Set ist ein portables Entwicklungs-/Integrationsprofil. Images müssen vor dem Anwenden gebaut und in eine erreichbare Registry geladen werden. Secrets sind absichtlich nicht produktionsfertig und müssen ersetzt werden.

```bash
kubectl apply -k deploy/k3s/
```

NetworkPolicies setzen Default-Deny. Die Wirksamkeit hängt vom installierten CNI ab.
