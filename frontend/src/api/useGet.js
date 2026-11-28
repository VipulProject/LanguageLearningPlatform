import { useCallback, useEffect, useState } from "react";
import api from "./client";

export function useGet(path) {
  const [version, setVersion] = useState(0);
  const [state, setState] = useState({ loading: Boolean(path), error: "", data: null, path });

  useEffect(() => {
    let active = true;
    setState((current) => ({
      loading: true,
      error: "",
      data: current.path === path ? current.data : null,
      path,
    }));
    if (!path) {
      setState({ loading: false, error: "", data: null, path });
      return undefined;
    }
    api
      .get(path)
      .then((response) => {
        if (active) setState({ loading: false, error: "", data: response.data, path });
      })
      .catch((error) => {
        if (active) setState({ loading: false, error: error.message, data: null, path });
      });
    return () => {
      active = false;
    };
  }, [path, version]);

  const reload = useCallback(() => setVersion((value) => value + 1), []);
  return { ...state, reload };
}
