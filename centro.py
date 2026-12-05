import time
from pathlib import Path

import streamlit as st
from acceso import verificar

BASE = Path(__file__).resolve().parent




def salir():
    for clave in list(st.session_state):
        del st.session_state[clave]


def ir(destino):
    st.session_state["seccion"] = destino


def vistas():
    usuario=st.session_state.get("sesion")
    if usuario and time.time()-st.session_state.get("actividad",0)>1800:
        salir()
        usuario=None
    if not usuario:
        _,centro,_=st.columns([1,2,1])
        with centro:
            st.title("Bodega WOM")
            st.write("Ingresa para consultar materiales, registrar entregas y revisar alertas.")
            with st.form("acceso",clear_on_submit=True):
                nombre=st.text_input("Usuario",max_chars=40)
                clave=st.text_input("Contraseña",type="password",max_chars=256)
                entrar=st.form_submit_button("Ingresar",type="primary")
            if entrar:
                if verificar(nombre,clave):
                    st.session_state.update(sesion=nombre.strip().lower(),actividad=time.time(),seccion="Inicio")
                    st.rerun()
                st.error("No se pudo iniciar sesión. Revisa tus datos. Tras cinco intentos fallidos espera cinco minutos.")
        return

    st.session_state["actividad"]=time.time()
    opciones={"Inicio":"","Técnicos y entregas":"Busca una persona y registra el material que recibe.",
              "Tendencias":"Explora las entregas por material y mes.",
              "Inventario y reposición":"Consulta el catálogo, el tamaño de pedido y el historial.",
              "Alertas mensuales":"Comprueba si se esperaba una entrega alta para un mes.",
              "Predicción a 5 días":"Calcula una alerta con el modelo entrenado sobre solicitudes simuladas."}
    st.sidebar.title("Bodega WOM")
    seccion=st.sidebar.radio("Ir a",list(opciones),key="seccion")
    st.sidebar.caption("Sesión de "+usuario)
    st.sidebar.button("Cerrar sesión",on_click=salir)
    if seccion=="Inicio":
        st.title("¿Qué necesitas hacer?")
        st.write("Selecciona una tarea para comenzar.")
        columnas=st.columns(2)
        for i,(destino,detalle) in enumerate(list(opciones.items())[1:]):
            with columnas[i%2].container(border=True):
                st.subheader(destino)
                st.write(detalle)
                st.button("Abrir "+destino.lower(),key="abrir"+str(i),on_click=ir,args=(destino,))
    elif seccion=="Tendencias":
        from tendencias import mostrar
        mostrar()
    elif seccion=="Predicción a 5 días":
        from vista_cinco import mostrar
        mostrar()
    elif seccion=="Alertas mensuales":
        from entregas_wom import mostrar_entregas
        mostrar_entregas()
    elif seccion=="Técnicos y entregas":
        import streamlit.components.v1 as componentes
        privado = BASE / "datos_locales" / "Tecnicos_y_entregas.html"
        directorio = privado if privado.is_file() else BASE / "Tecnicos_demo.html"
        if not privado.is_file():
            st.caption("Directorio de demostración con códigos de técnico.")
        componentes.html(directorio.read_text(encoding="utf-8"),height=1000,scrolling=True)
    else:
        try:
            import catalogo_wom as stock
            datos=stock.cargar_inventario(stock.CARPETA)
            opcion=st.selectbox("Consulta",["Catálogo","Evaluar reposición","Historial de consultas","Comparar políticas","Alertas históricas simuladas"])
            if opcion=="Catálogo":stock.mostrar_catalogo(datos)
            elif opcion=="Evaluar reposición":stock.mostrar_reposicion(datos)
            elif opcion=="Historial de consultas":stock.mostrar_historial()
            elif opcion=="Comparar políticas":stock.mostrar_politicas()
            else:stock.mostrar_alertas(datos)
        except (ImportError,OSError,KeyError,ValueError) as error:
            st.error(f"No se pudo abrir el catálogo del proyecto. {error}")


def iniciar():
    st.set_page_config(page_title="Bodega WOM", page_icon="📦", layout="wide")
    st.navigation([st.Page(vistas, title="Bodega WOM", default=True)], position="hidden").run()


if __name__ == "__main__":
    iniciar()
