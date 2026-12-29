<?php
/* ============================================================================
   Made with Open Code (AI) for the world
   TRANSLATION ENGINE CONFIG - written by the settings page (settings/index.php)
   ============================================================================ */
/* $TRANSLATION_ENGINE decides which service translates the UI texts:
      'auto'            -> LibreTranslate if reachable, otherwise
                           MyMemory, then Google Cloud Translate
      'mymemory'        -> always MyMemory (free web service)
      'libretranslate'  -> always the own LibreTranslate server
                           ($LIBRETRANSLATE_URL)
      'google'          -> always Google Cloud Translate
      'none'            -> no translation (always English)
 */

$TRANSLATION_ENGINE = 'auto';

$LIBRETRANSLATE_URL = '';
