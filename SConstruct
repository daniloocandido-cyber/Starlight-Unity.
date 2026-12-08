env = SConscript("godot-cpp/SConstruct")
env.Append(CPPPATH=["native", "src"])
if env["platform"] == "android":
    env.Append(LINKFLAGS=["-Wl,-z,max-page-size=16384", "-static-libstdc++"])
lib = env.SharedLibrary("game/bin/libstudio" + env["suffix"] + env["SHLIBSUFFIX"], ["native/core.cpp"])
Default(lib)
