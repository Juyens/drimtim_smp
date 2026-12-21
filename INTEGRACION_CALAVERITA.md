# Integracion de Calaverita

La rama `calaverita/integracion` combina los plugins de Drimtim y Calaverita sobre Paper 26.2-135. El servidor se encuentra en `servers/survival/files/`.

## Dependencias

`mcnet fetch --server survival` recupera los JAR registrados con URL publica. Las dependencias sin URL deben estar presentes localmente con su SHA-256 exacto o distribuirse mediante el bucket privado acordado por el equipo, con las licencias correspondientes. No se debe incluir los JAR ni las credenciales en Git.

El bucket privado `drimtim-smp` ya fue comprobado y contiene todos los JAR registrados. `mcnet validate --bucket --server survival` paso correctamente. Los colaboradores deben configurar las variables `MCNET_BUCKET_*` en su `.env` privado y ejecutar `mcnet fetch --server survival`.

## Mundos y recursos

Los mundos y las regiones de dungeons se copian localmente. En la carpeta de origen existe el archivo `Calaverita-Mundos-Privado.zip` con el mundo de Calaverita y la plantilla de MythicDungeons `world2`, sin datos de jugadores. El mundo de Drimtim no se descarga mediante Git y actualmente usa TerraformGenerator; coordinar la importacion del lobby y sus NPC en un mundo independiente antes de modificar el mundo principal de produccion.

Los modelos de BetterModel, las texturas y el resource pack unificado se distribuyen mediante un archivo privado en el mismo bucket. El manifiesto `manifests/survival/calaverita-assets.json` registra su clave y SHA-256.

Con el servidor detenido, desde la raiz del repositorio y con el `.env` del bucket configurado:

```powershell
python -m pip install boto3
python sync-calaverita-assets.py fetch
```

El comando comprueba el hash, instala los modelos y las texturas, y publica el pack en la carpeta self-host de ExecutableItems. Ejecuta `mcnet fetch --server survival` si faltan los JAR y luego inicia el servidor.

Cuando actualices modelos, regenera el build de BetterModel, detén el servidor y ejecuta `python servers/survival/files/ActualizarResourcePack.py` y `python sync-calaverita-assets.py publish`. Versiona el manifiesto actualizado para que todos los colaboradores descarguen exactamente la misma version.

## Validacion

Antes de versionar cambios, ejecutar `mcnet rules sync --server survival` y `mcnet validate --server survival`. Revisar las rutas incluidas en Git. Los manifiestos controlan archivos compartibles; las bases de datos, los secretos y los assets privados permanecen locales.

## Prueba local

Paper inicio correctamente con 36 plugins, 41 ExecutableItems y tres scripts de Calaverita. El servidor de prueba se detuvo despues de la comprobacion. InteractiveChat registro un error al deshabilitarse, pendiente de revisar por separado.
