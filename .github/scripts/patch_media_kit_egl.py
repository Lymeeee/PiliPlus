#!/usr/bin/env python3
import glob
import sys

pub_dir = sys.argv[1]
paths = glob.glob(f"{pub_dir}/git/media-kit-*/media_kit_video/linux/video_output.cc")
assert paths, f"media_kit_video/linux/video_output.cc not found in {pub_dir}"

old1 = """    // Get Flutter's current EGL display (DO NOT share context)
    EGLDisplay flutter_display = eglGetCurrentDisplay();
    EGLContext flutter_context = eglGetCurrentContext();
    EGLSurface flutter_draw_surface = eglGetCurrentSurface(EGL_DRAW);
    EGLSurface flutter_read_surface = eglGetCurrentSurface(EGL_READ);
    
    if (flutter_display != EGL_NO_DISPLAY && flutter_context != EGL_NO_CONTEXT) {
      self->egl_display = flutter_display;
      
      // Bind OpenGL ES API (Flutter uses OpenGL ES on Linux)
      eglBindAPI(EGL_OPENGL_ES_API);
      
      // Query Flutter's EGL config and reuse it for compatibility
      EGLConfig config = NULL;
      EGLint config_id = 0;
      
      if (eglQueryContext(self->egl_display, flutter_context, EGL_CONFIG_ID, &config_id)) {
        g_print("media_kit: VideoOutput: Flutter's EGL config ID: %d\\n", config_id);
        
        // Get Flutter's exact config
        EGLint num_configs = 0;
        EGLint config_attribs[] = { EGL_CONFIG_ID, config_id, EGL_NONE };
        
        if (eglChooseConfig(self->egl_display, config_attribs, &config, 1, &num_configs) && num_configs > 0) {
          g_print("media_kit: VideoOutput: Using Flutter's EGL config.\\n");
        } else {
          g_printerr("media_kit: VideoOutput: Failed to get Flutter's EGL config by ID.\\n");
          config = NULL;
        }
      } else {
        g_printerr("media_kit: VideoOutput: Failed to query Flutter's EGL config ID.\\n");
      }"""

new1 = """    // Get Flutter's current EGL display (DO NOT share context)
    EGLDisplay flutter_display = eglGetCurrentDisplay();
    EGLContext flutter_context = eglGetCurrentContext();
    EGLSurface flutter_draw_surface = eglGetCurrentSurface(EGL_DRAW);
    EGLSurface flutter_read_surface = eglGetCurrentSurface(EGL_READ);

    EGLDisplay target_display = flutter_display;
    if (target_display == EGL_NO_DISPLAY) {
      GdkDisplay* gdk_display = gdk_display_get_default();
      if (GDK_IS_WAYLAND_DISPLAY(gdk_display)) {
        target_display = eglGetDisplay(
            (EGLNativeDisplayType)gdk_wayland_display_get_wl_display(gdk_display));
      } else if (GDK_IS_X11_DISPLAY(gdk_display)) {
        target_display = eglGetDisplay(
            (EGLNativeDisplayType)gdk_x11_display_get_xdisplay(gdk_display));
      }
      if (target_display != EGL_NO_DISPLAY) {
        eglInitialize(target_display, NULL, NULL);
      }
    }

    if (target_display != EGL_NO_DISPLAY) {
      self->egl_display = target_display;
      
      // Bind OpenGL ES API (Flutter uses OpenGL ES on Linux)
      eglBindAPI(EGL_OPENGL_ES_API);
      
      // Query Flutter's EGL config and reuse it for compatibility
      EGLConfig config = NULL;
      EGLint config_id = 0;
      
      if (flutter_context != EGL_NO_CONTEXT &&
          eglQueryContext(self->egl_display, flutter_context, EGL_CONFIG_ID, &config_id)) {
        g_print("media_kit: VideoOutput: Flutter's EGL config ID: %d\\n", config_id);
        
        // Get Flutter's exact config
        EGLint num_configs = 0;
        EGLint config_attribs[] = { EGL_CONFIG_ID, config_id, EGL_NONE };
        
        if (eglChooseConfig(self->egl_display, config_attribs, &config, 1, &num_configs) && num_configs > 0) {
          g_print("media_kit: VideoOutput: Using Flutter's EGL config.\\n");
        } else {
          g_printerr("media_kit: VideoOutput: Failed to get Flutter's EGL config by ID.\\n");
          config = NULL;
        }
      } else {
        EGLint num_configs = 0;
        EGLint fallback_attribs[] = {
            EGL_SURFACE_TYPE, EGL_WINDOW_BIT,
            EGL_RENDERABLE_TYPE, EGL_OPENGL_ES2_BIT,
            EGL_RED_SIZE, 8,
            EGL_GREEN_SIZE, 8,
            EGL_BLUE_SIZE, 8,
            EGL_ALPHA_SIZE, 8,
            EGL_NONE,
        };
        if (eglChooseConfig(self->egl_display, fallback_attribs, &config, 1, &num_configs) && num_configs > 0) {
          g_print("media_kit: VideoOutput: Using fallback ES2 EGL config.\\n");
        } else {
          EGLint minimal_attribs[] = {
              EGL_RENDERABLE_TYPE, EGL_OPENGL_ES2_BIT,
              EGL_NONE,
          };
          if (eglChooseConfig(self->egl_display, minimal_attribs, &config, 1, &num_configs) && num_configs > 0) {
            g_print("media_kit: VideoOutput: Using minimal ES2 EGL config.\\n");
          } else {
            config = NULL;
          }
        }
      }"""

old2 = """            // Restore Flutter's context
            eglMakeCurrent(flutter_display, flutter_draw_surface, flutter_read_surface, flutter_context);"""

new2 = """            // Restore Flutter's context
            if (flutter_context != EGL_NO_CONTEXT) {
              eglMakeCurrent(flutter_display, flutter_draw_surface, flutter_read_surface, flutter_context);
            } else {
              eglMakeCurrent(self->egl_display, EGL_NO_SURFACE, EGL_NO_SURFACE, EGL_NO_CONTEXT);
            }"""

for p in paths:
    with open(p, "r", encoding="utf-8") as f:
        s = f.read()
    if "Using fallback ES2 EGL config." in s:
        print("Already patched:", p)
        continue
    assert old1 in s, f"old1 not found in {p}"
    assert old2 in s, f"old2 not found in {p}"
    s = s.replace(old1, new1, 1).replace(old2, new2, 1)
    with open(p, "w", encoding="utf-8") as f:
        f.write(s)
    print("Patched:", p)
