# IR Remote Manager

[![HACS](https://img.shields.io/badge/HACS-Custom-orange.svg)](https://github.com/hacs/integration)
[![HA Version](https://img.shields.io/badge/Home%20Assistant-%E2%89%A52023.6-blue)](https://www.home-assistant.io)

Intégration Home Assistant pour gérer des télécommandes IR via des appareils **Zigbee2MQTT** (ex: Tuya ZS06, Moes IR, etc.).  
Installable via **HACS** comme une vraie intégration Python, sans package YAML ni `shell_command`.

---

## Fonctionnalités

- 📡 **Apprentissage** de codes IR depuis un appareil Z2M  
- 💾 **Stockage** des codes dans `/config/ir_codes.json`  
- 📤 **Envoi** de codes IR vers n'importe quel émetteur Z2M  
- 🔧 **Gestion complète** : télécommandes, boutons, appareils Zigbee  
- 🖥️ Toutes les entités créées automatiquement — **aucun YAML manuel requis**

---

## Installation via HACS

1. Dans HACS → **Intégrations** → menu ⋮ → **Dépôts personnalisés**
2. Ajouter l'URL du dépôt, catégorie **Intégration**
3. Chercher **IR Remote Manager** et installer
4. Redémarrer Home Assistant
5. Aller dans **Paramètres → Appareils & Services → Ajouter une intégration** → chercher *IR Remote Manager*

### Ou via `configuration.yaml`

```yaml
ir_remote_manager:
```

---

## Migration depuis l'ancienne version (package YAML)

1. Copier l'ancien fichier de données :
   ```bash
   cp /config/packages/ir_manager/ir_codes.json /config/ir_codes.json
   ```
2. Supprimer (ou désactiver) le package `ir_manager.yaml` de votre `configuration.yaml`
3. Supprimer les anciens blocs `command_line:`, `shell_command:`, `input_text:`, `input_select:`, `input_boolean:` liés à IR
4. Installer la nouvelle intégration
5. Mettre à jour le dashboard Lovelace (voir [`lovelace/dashboard.yaml`](lovelace/dashboard.yaml))

---

## Entités créées automatiquement

| Ancien entity_id | Nouveau entity_id | Type |
|---|---|---|
| `sensor.ir_remotes_db` | `sensor.ir_remotes_db` ✅ | Sensor |
| `input_text.ir_new_remote_name` | `text.ir_new_remote_name` | Text |
| `input_text.ir_new_button_name` | `text.ir_new_button_name` | Text |
| `input_text.ir_config_new_zigbee_label` | `text.ir_config_new_zigbee_label` | Text |
| `input_text.ir_config_new_zigbee` | `text.ir_config_new_zigbee` | Text |
| `input_text.ir_status` | `text.ir_status` | Text |
| `input_select.ir_selected_remote` | `select.ir_selected_remote` | Select |
| `input_select.ir_selected_button` | `select.ir_selected_button` | Select |
| `input_select.ir_send_selected_remote` | `select.ir_send_selected_remote` | Select |
| `input_select.ir_send_selected_button` | `select.ir_send_selected_button` | Select |
| `input_select.ir_learn_device` | `select.ir_learn_device` | Select |
| `input_select.ir_send_device` | `select.ir_send_device` | Select |
| `input_select.ir_delete_device` | `select.ir_delete_device` | Select |
| `input_boolean.ir_learning_active` | `switch.ir_learning_active` | Switch |
| `input_boolean.ir_code_ready` | `switch.ir_code_ready` | Switch |

---

## Services disponibles

| Service | Description | Paramètres (optionnels) |
|---|---|---|
| `ir_remote_manager.reload` | Recharge `ir_codes.json` | — |
| `ir_remote_manager.create_remote` | Crée une télécommande | `name` |
| `ir_remote_manager.delete_remote` | Supprime une télécommande | `remote_name` |
| `ir_remote_manager.save_button` | Sauvegarde un code IR | `remote`, `button`, `code` |
| `ir_remote_manager.delete_button` | Supprime un bouton | `remote`, `button` |
| `ir_remote_manager.add_zigbee` | Ajoute un appareil Z2M | `label`, `zigbee_id` |
| `ir_remote_manager.del_zigbee` | Supprime un appareil Z2M | `label` |
| `ir_remote_manager.start_learning` | Lance l'apprentissage IR (20s) | — |
| `ir_remote_manager.save_learned_code` | Sauvegarde le code capturé | `remote`, `button`, `code` |
| `ir_remote_manager.learn_and_save` | Apprentissage + sauvegarde auto | — |
| `ir_remote_manager.send_code` | Envoie un code IR via MQTT | `remote`, `button`, `device` |

> Tous les services fonctionnent **sans paramètres** depuis le dashboard (ils lisent les valeurs des entités select/text courantes), et **avec paramètres** dans les automations.

---

## Exemple automation

```yaml
automation:
  - alias: "Éteindre TV au coucher"
    trigger:
      - platform: time
        at: "22:30:00"
    action:
      - service: ir_remote_manager.send_code
        data:
          remote: "TV Samsung"
          button: "Power"
          device: "IR Salon"
```

---

## Structure du dépôt

```
custom_components/
  ir_remote_manager/
    __init__.py          # Services + setup
    manifest.json        # Métadonnées HACS/HA
    config_flow.py       # Installation UI & YAML
    coordinator.py       # DataUpdateCoordinator
    store.py             # Lecture/écriture ir_codes.json
    const.py             # Constantes
    sensor.py            # sensor.ir_remotes_db
    text.py              # text.ir_*
    select.py            # select.ir_*
    switch.py            # switch.ir_*
    services.yaml        # Descriptions des services
    strings.json         # Libellés UI
    translations/
      fr.json
      en.json
lovelace/
  dashboard.yaml         # Dashboard prêt à coller dans l'éditeur YAML
hacs.json
README.md
```

---

## Prérequis

- Home Assistant ≥ 2023.6.0
- Zigbee2MQTT avec au moins un appareil IR (ex: Tuya ZS06)
- Intégration MQTT active dans HA

