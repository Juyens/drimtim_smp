# Integracion de Calaverita

La rama `calaverita/integracion` combina los plugins de Drimtim y Calaverita sobre Paper 26.2-135. El servidor se encuentra en `servers/survival/files/`.

## Dependencias

`mcnet fetch --server survival` recupera los JAR registrados con URL publica. Las dependencias sin URL deben estar presentes localmente con su SHA-256 exacto o distribuirse mediante el bucket privado acordado por el equipo, con las licencias correspondientes. No se debe incluir los JAR ni las credenciales en Git.

El bucket privado `drimtim-smp` guarda solo los JAR sin URL publica (los premium), los modelos y las texturas. Los demas JAR se descargan de su URL. Los colaboradores deben configurar las variables `MCNET_BUCKET_*` en su `.env` privado y ejecutar `mcnet fetch --server survival`. Para subir JAR nuevos, usar `mcnet upload --private-only`.

## Mundos y recursos

Los mundos y las regiones de dungeons se copian localmente. En la carpeta de origen existe el archivo `Calaverita-Mundos-Privado.zip` con el mundo de Calaverita y la plantilla de MythicDungeons `world2`, sin datos de jugadores. El mundo de Drimtim no se descarga mediante Git y actualmente usa TerraformGenerator; coordinar la importacion del lobby y sus NPC en un mundo independiente antes de modificar el mundo principal de produccion.

Los modelos de BetterModel y las texturas de `resourcepack-assets` se guardan en el mismo bucket mediante las reglas `bucket` de los manifiestos. Git solo contiene sus nombres y hashes, en `servers/survival/bucket.json`. Se necesita mcnet 0.3.0 o posterior.

ExecutableItems envia un solo resource pack a los jugadores, asi que `ActualizarResourcePack.py` une el pack que genera BetterModel con las texturas de `resourcepack-assets`. Cada equipo arma el suyo, con el `.env` del bucket configurado:

1. Con el servidor detenido, ejecuta `mcnet upgrade` y `mcnet fetch --server survival`.
2. Inicia el servidor para que BetterModel genere `plugins/BetterModel/build.zip` con los modelos nuevos y luego detenlo.
3. Ejecuta `python servers/survival/files/ActualizarResourcePack.py`. El pack queda en `plugins/ExecutableItems/__textures__/Calaverita-ResourcePack-26.2.zip`.
4. Inicia el servidor.

Repite estos pasos cuando `mcnet fetch` traiga modelos o texturas nuevos.

Cuando cambies un modelo o una textura, ejecuta `mcnet upload --private-only` y versiona `servers/survival/bucket.json`.

## Validacion

Antes de versionar cambios, ejecutar `mcnet rules sync --server survival` y `mcnet validate --server survival`. Revisar las rutas incluidas en Git. Los manifiestos controlan archivos compartibles; las bases de datos, los secretos y los assets privados permanecen locales.

## Prueba local

Paper inicio correctamente con 36 plugins, 41 ExecutableItems y tres scripts de Calaverita. El servidor de prueba se detuvo despues de la comprobacion. InteractiveChat registro un error al deshabilitarse, pendiente de revisar por separado.
