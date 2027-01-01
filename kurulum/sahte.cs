using System;using System.IO;using System.Reflection;using System.Threading;
static class S{static int Main(){string e=Assembly.GetExecutingAssembly().Location;string v=Path.GetFileName(Path.GetDirectoryName(e));
File.AppendAllText(Path.Combine(Path.GetDirectoryName(e),"..","..","acilan.txt"),v+"\n");if(v=="1.3"){Thread.Sleep(500);return 9;}Thread.Sleep(1500);return 0;}}
